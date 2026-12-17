from datetime import timedelta
from django.utils import timezone
from django.contrib.auth import authenticate
from django.db import transaction
from django.db.models import Q
from django.conf import settings

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.authentication import CSRFCheck
from rest_framework import exceptions

from auditlogs.models import AuditLog
from auditlogs.services import AuditLogsServices

from .models import FailedLoginAttempt, User


MAX_FAILED_ATTEMPTS = 50
LOCKOUT_DURATION = timedelta(minutes=15)



def normalize_identifier(identifier):
    """
    Normalize an email or phone number.
    """
    identifier = identifier.strip()

    if "@" in identifier:
        email = User.objects.normalize_email(identifier)
        return {"email": email}

    return {"phone_number": identifier}


@transaction.atomic
def authenticate_with_lockout(request, identifier, password):
    """
    Authenticate a user and apply account lockout after
    MAX_FAILED_ATTEMPTS consecutive failed attempts.

    Returns: (user, is_locked)
    """
    dict_identifier = normalize_identifier(identifier)

    user = User.objects.filter(**dict_identifier)

    if not user:
        return None, False

    # create or retrieve the tracking record
    attempt, created = FailedLoginAttempt.objects.get_or_create(user=user.first())

    # Lock this record while checking/updating its counter.
    attempt = FailedLoginAttempt.objects.select_for_update().get(
        pk=attempt.pk
    )

    # Reject login while the account is locked.
    if attempt.locked_until and attempt.locked_until >= timezone.now():
        return None, True

    # Reset an expired lockout.
    if attempt.locked_until and attempt.locked_until <= timezone.now():
        attempt.failed_attempts = 0
        attempt.locked_until = None
        attempt.save(update_fields=[
            "failed_attempts", "locked_until", "updated_at"
        ])

    # Try normal Django authentication.
    user = authenticate(identifier=identifier, password=password)

    if user is not None:
        # Successful login: clear the failure record.
        attempt.delete()
        return user, False

    AuditLogsServices.create_audit_log(
            request=request,
            instance=user,
            action=AuditLog.ActionChoices.FAILED_LOGIN,
            description="Failed login attempt."
        )

    # Failed login: increase the counter.
    attempt.failed_attempts += 1
    attempt.last_failed_at = timezone.now()

    # Lock the account after the fifth failure.
    if attempt.failed_attempts >= MAX_FAILED_ATTEMPTS:
        attempt.locked_until = timezone.now() + LOCKOUT_DURATION

    attempt.save(update_fields=[
        "failed_attempts",
        "last_failed_at",
        "locked_until",
        "updated_at",
    ])

    return None, False


class CookieJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        raw_token = request.COOKIES.get(settings.ACCESS_COOKIE_NAME)
        if raw_token is None:
            return None
        validated = self.get_validated_token(raw_token) # raise 401 if expired
        self.enforce_csrf(request)
        return self.get_user(validated), validated

    def enforce_csrf(self, request):
        # Cookies are sent automatically, so POST/PUT/PATCH/DELETE need CSRF protection
        check = CSRFCheck(lambda r: None)
        check.process_request(request)
        reason = check.process_view(request, None, (), {})
        if reason:
            raise exceptions.PermissionDenied(f"CSRF Failed: {reason}")