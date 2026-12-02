from celery import shared_task

from django.utils import timezone
from django.db import transaction

from .models import AppointmentReminder, Appointment
from .services.reminders import get_appointment_date
from .services.sms import send_sms



@shared_task
def send_due_appointment_reminders():
    now = timezone.now()

    eligible_statuses = [
        Appointment.Status.SCHEDULED,
        Appointment.Status.CONFIRMED
    ]

    sent_count = 0

    while True:
        # Claim one reminder at a time to avoid
        # two workers sending the same reminder.
        # skip_locked=True: If another Celery worker has locked a reminder, skip it.
        # of=("self",): Lock only the AppointmentReminder row, not the related appointment, patient, doctor, or slot rows.
        with transaction.atomic():
            reminder = (
                AppointmentReminder.objects
                .select_for_update(skip_locked=True, of=("self",))
                .select_related(
                    "appointment__patient__user",
                    "appointment__doctor__user",
                    "appointment__slot",
                ).filter(
                    status=AppointmentReminder.Status.PENDING,
                    scheduled_for__lte=now,
                    appointment__status__in=eligible_statuses,
                ).order_by("scheduled_for").first()
            )

            if reminder is None:
                break

            reminder.Status = AppointmentReminder.Status.PROCESSING
            reminder.attempts += 1
            reminder.save(update_fields=["status", "attempts"])

        appointment = reminder.appointment

        try:
            # Recheck appointment timing and status.
            appointment_datetime = get_appointment_date(appointment)

            if (
                appointment.status not in eligible_statuses
                or appointment_datetime is None
                or appointment_datetime <= timezone.now()
            ):
                reminder.status = AppointmentReminder.Status.CANCELLED
                reminder.save(update_fields=["status"])
                continue

            patient = appointment.patient
            phone_number = patient.user.phone_number
            doctor_name = appointment.doctor.user.full_name

            if reminder.reminder_type == AppointmentReminder.ReminderType.DAY_BEFORE:
                timing = "in 24 hours"
            else:
                timing = "in 1 hour"

            message = (
                f"Dear Patient, this is a reminder that your "
                f"appointment with Dr. {doctor_name} is scheduled "
                f"{timing}. Appointment number: "
                f"{appointment.appointment_number}. "
                f"Thank you."
            )

            send_sms(phone_number, message)

            reminder.status = AppointmentReminder.Status.SENT
            reminder.sent_at = timezone.now()
            reminder.last_error = None
            reminder.save(update_fields=["status", "sent_at", "last_error"])

            sent_count += 1
        except Exception as exc:
            reminder.last_error = str(exc)
            if reminder.attempts >= 3:
                reminder.status = AppointmentReminder.Status.FAILED
            else:
                # The next Beat run will retry it.
                reminder.status = AppointmentReminder.Status.PENDING
            reminder.save(update_fields=["status", "last_error"])

        return f"{sent_count} appointment reminders sent."
