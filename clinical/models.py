from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator

from appointments.models import Appointment
# from .services import generate_slip_number

User = get_user_model()




class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class AppointmentSlip(TimeStampedModel):
    appointment = models.OneToOneField(Appointment, on_delete=models.PROTECT, related_name="appointment_slip")
    slip_number = models.CharField(max_length=40, unique=True, db_index=True)

    # Store only the hash of the QR secret.
    qr_token_hash = models.CharField(max_length=128, blank=True)
    issued_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="issued_appointment_slips")
    issued_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    # def save(self, *args, **kwargs):
    #     if not self.slip_number:
    #         new_id = generate_slip_number()
    #         while AppointmentSlip.objects.filter(slip_number=new_id).exists():
    #             new_id = generate_slip_number()
    #         self.slip_number = new_id
    #     return super().save(*args, **kwargs)

    def __str__(self):
        return self.slip_number


class SlipPrintEvent(TimeStampedModel):
    class PrintType(models.TextChoices):
        ORIGINAL = "ORIGINAL", "Original"
        REPRINT = "REPRINT", "Reprint"

    slip = models.ForeignKey(AppointmentSlip,on_delete=models.PROTECT, related_name="print_events")
    print_type = models.CharField(max_length=15, choices=PrintType.choices)
    printed_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="printed_appointment_slips")
    printed_at = models.DateTimeField(auto_now_add=True)
    reason = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-printed_at"]

    def __str__(self):
        return f"{self.slip.slip_number} - {self.print_type}"


class Encounter(TimeStampedModel):
    class Status(models.TextChoices):
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    appointment = models.OneToOneField("appointments.Appointment", on_delete=models.PROTECT, related_name="encounter")

    # Explicit doctor snapshot/reference for clinical ownership.
    doctor = models.ForeignKey("accounts.DoctorProfile", on_delete=models.PROTECT, related_name="encounters")
    symptoms = models.TextField(blank=True)
    examination_findings = models.TextField(blank=True)
    diagnosis = models.TextField(blank=True)
    clinical_notes = models.TextField(blank=True)
    treatment_plan = models.TextField(blank=True)
    follow_up_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IN_PROGRESS)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="created_encounters")
    started_at = models.DateTimeField()
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Encounter: {self.appointment.appointment_number}"


class ClinicalDocument(TimeStampedModel):
    class DocumentType(models.TextChoices):
        SIGNED_OPD_SLIP = "SIGNED_OPD_SLIP", "Signed OPD Slip"
        PRESCRIPTION = "PRESCRIPTION", "Prescription"
        LAB_REQUEST = "LAB_REQUEST", "Lab Request"
        EXTERNAL_REPORT = "EXTERNAL_REPORT", "External Report"
        OTHER = "OTHER", "Other"

    class Source(models.TextChoices):
        PAPER = "PAPER", "Paper"
        DIGITAL = "DIGITAL", "Digital"

    class VerificationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"

    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name="documents")
    document_type = models.CharField(max_length=30, choices=DocumentType.choices)
    source = models.CharField(max_length=10, choices=Source.choices)

    # Configure private storage. Do not expose this through public MEDIA URLs.
    file = models.FileField(upload_to="clinical/private/")

    uploaded_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="uploaded_clinical_documents")
    verification_status = models.CharField(max_length=15, choices=VerificationStatus.choices, default=VerificationStatus.PENDING)
    verified_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="verified_clinical_documents", null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    description = models.CharField(max_length=255, blank=True)


class Vitals(TimeStampedModel):
    encounter = models.ForeignKey(Encounter,on_delete=models.PROTECT, related_name="vitals")
    systolic_bp = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(40), MaxValueValidator(300)],
    )

    diastolic_bp = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(20), MaxValueValidator(200)],
    )

    heart_rate = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(20), MaxValueValidator(250)],
    )

    temperature_c = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[MinValueValidator(25), MaxValueValidator(45)],
    )

    respiratory_rate = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
    )

    oxygen_saturation = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )

    weight_kg = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )

    height_cm = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )

    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="recorded_vitals")
    recorded_at = models.DateTimeField()

    class Meta:
        ordering = ["-recorded_at"]


class Medicine(TimeStampedModel):
    generic_name = models.CharField(max_length=255)
    brand_name = models.CharField(max_length=255, blank=True)
    strength = models.CharField(max_length=100, blank=True)
    dosage_form = models.CharField(max_length=100, blank=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        indexes = [
            models.Index(fields=["generic_name"]),
            models.Index(fields=["brand_name"]),
        ]

    def __str__(self):
        return self.brand_name or self.generic_name


class Prescription(TimeStampedModel):
    # source="DIGITAL": doctor entered the prescription directly.
    # source="PAPER": prescription was written on paper and digitized.
    # prescribed_by: the doctor who authorized it.
    # transcribed_by: the staff member who entered the paper instructions.
    # source_document: the supporting paper scan, where available.
    
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        ISSUED = "ISSUED", "Issued"
        CANCELLED = "CANCELLED", "Cancelled"

    class Source(models.TextChoices):
        DIGITAL = "DIGITAL", "Digital"
        PAPER = "PAPER", "Paper"

    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name="prescriptions")
    prescription_number = models.CharField(max_length=50, unique=True)
    prescribed_by = models.ForeignKey("accounts.DoctorProfile", on_delete=models.PROTECT, related_name="prescriptions")
    source = models.CharField(max_length=10, choices=Source.choices)
    source_document = models.ForeignKey(
        ClinicalDocument,
        on_delete=models.PROTECT,
        related_name="prescriptions",
        null=True,
        blank=True,
    )

    transcribed_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="transcribed_prescriptions",
        null=True,
        blank=True,
    )

    transcribed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.DRAFT)
    notes = models.TextField(blank=True)
    issued_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.TextField(blank=True)

    def __str__(self):
        return self.prescription_number


class PrescriptionItem(TimeStampedModel):
    prescription = models.ForeignKey(Prescription, on_delete=models.PROTECT, related_name="items")
    medicine = models.ForeignKey(Medicine, on_delete=models.PROTECT, related_name="prescription_items", null=True, blank=True)

    # Snapshots preserve exactly what was prescribed,
    # even if the medicine catalog changes later.
    medicine_name = models.CharField(max_length=255)
    strength = models.CharField(max_length=100, blank=True)
    dosage = models.CharField(max_length=150)
    route = models.CharField(max_length=100, blank=True)
    frequency = models.CharField(max_length=150)
    duration_days = models.PositiveSmallIntegerField(null=True, blank=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    instructions = models.TextField(blank=True)

    def __str__(self):
        return self.medicine_name