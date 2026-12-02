from django.core import signing
from django.core.mail import send_mail
from django.urls import reverse
from django.conf import settings
from django.contrib.auth import get_user_model

from celery import shared_task


User = get_user_model()


VERIFICATION_SALT = "staff-email-verification"
VERIFICATION_MAX_AGE = 60 * 60  # 1 hours


def generate_staff_verification_token(user_id):
    return signing.dumps(
        {"user_id": str(user_id)},
        salt=VERIFICATION_SALT
    )


@shared_task
def send_verification_email(*, user_id, scheme, host):
    token = generate_staff_verification_token(user_id)
    path = reverse("verify-staff-email")
    verification_url = f"{scheme}://{host}{path}?token={token}"
    print(verification_url)
    user = User.objects.get(user_id=user_id)

    subject = "Verify your hospital staff account"
    message = f"""
                Hello {user.full_name},
                Your staff account has been created successfully.
                Please verify your email address using the link below:
                {verification_url}
                This link will expire in 24 hours.
                If you did not expect this email, please contact your hospital administrator.
            """

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False
    )
    return f"Send to: {user.email}"