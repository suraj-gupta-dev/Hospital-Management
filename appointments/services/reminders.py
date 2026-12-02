from datetime import datetime, timedelta
from django.utils import timezone

from appointments.models import Appointment, AppointmentReminder


def get_appointment_date(appointment):
    """
    Combine appointment date and slot time into
    a timezone-aware datetime.
    """
    if not appointment:
        return None

    appointment_time = appointment.slot.appointment_time

    appointment_date = datetime.combine(
        appointment.appointment_date,
        appointment_time
    )

    return timezone.make_aware(
        appointment_date,
        timezone.get_current_timezone()
    )


def cancel_pending_reminders(appointment):
    """
    Cancel reminders that have not been sent.
    """
    AppointmentReminder.objects.filter(
        appointment=appointment,
        status__in=[
            AppointmentReminder.Status.PENDING,
            AppointmentReminder.Status.CANCELLED
        ]
    ).update(status=AppointmentReminder.Status.CANCELLED)


def schedule_appointment_reminders(appointment):
    """
    Create or update 24-hour and 1-hour reminders.
    """
    eligible_statuses = [
        Appointment.Status.SCHEDULED,
        Appointment.Status.CONFIRMED
    ]

    if appointment.status not in eligible_statuses:
        cancel_pending_reminders(appointment)
        return

    appointment_datetime = get_appointment_date(appointment)

    if appointment_datetime is None:
        cancel_pending_reminders(appointment)
        return

    now = timezone.now()

    reminder_schedule = {
        AppointmentReminder.ReminderType.DAY_BEFORE: appointment_datetime - timedelta(hours=24),
        AppointmentReminder.ReminderType.HOUR_BEFORE: appointment_datetime - timedelta(hours=1)
    }

    for reminder_type, scheduled_for in reminder_schedule.items():
        reminder, created = AppointmentReminder.objects.get_or_create(
            appointment=appointment,
            reminder_type=reminder_type,
            defaults={
                "scheduled_for": scheduled_for,
                "status": AppointmentReminder.Status.PENDING
            }
        )

        if created:
            # Do not send reminders whose scheduled time has passed.
            if scheduled_for <= now:
                reminder.Status = AppointmentReminder.Status.CANCELLED
                reminder.save(update_fields=["status"])
            continue

        # Do not overwrite reminders already being processed
        # or successfully sent.
        if reminder.Status in [AppointmentReminder.Status.SENT, AppointmentReminder.Status.PENDING]:
            continue

        if scheduled_for <= now:
            reminder.Status = AppointmentReminder.Status.CANCELLED
        else:
            reminder.scheduled_for = scheduled_for
            reminder.Status = AppointmentReminder.Status.PENDING
            reminder.attempts = 0
            reminder.last_error = None

        reminder.save()