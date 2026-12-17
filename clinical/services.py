import secrets
import string
from django.utils import timezone
from django.db import transaction
from django.contrib.auth.hashers import make_password, check_password

from clinical.models import AppointmentSlip, SlipPrintEvent




# this is used in AppointmentSlip model.
def generate_slip_number():
    alphanumeric = string.ascii_uppercase + string.digits
    random_part = "".join(secrets.choice(alphanumeric) for _ in range(4))
    date_part = timezone.now().strftime("%y%m%d")
    return f"OPD-{date_part}-{random_part}"


@transaction.atomic
def issue_appointment_slip(appointment, user):
    raw_secret = secrets.token_urlsafe(32)

    slip = AppointmentSlip.objects.create(
        appointment=appointment,
        qr_token_hash=make_password(raw_secret),
        issued_by=user,
    )

    SlipPrintEvent.objects.create(
        slip=slip,
        print_type=SlipPrintEvent.PrintType.ORIGINAL,
        printed_by=user,
    )

    return slip, raw_secret


def verify_slip_qr_secret(slip, raw_secret):
    if not slip.is_active:
        return False

    if not slip.qr_token_hash:
        return False

    return check_password(raw_secret, slip.qr_token_hash)