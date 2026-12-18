import uuid

from django.db import models
from django.core.validators import (
    FileExtensionValidator,
    MaxValueValidator,
)
from django.core.exceptions import ValidationError


def generate_tracking_code():
    return uuid.uuid4().hex[:12].upper()


def resume_upload_path(instance, filename):
    return f"resumes/{instance.application.tracking_code}/{uuid.uuid4().hex}.pdf"


def validate_resume_size(file):
    max_size = 5 * 1024 * 1024

    if file.size > max_size:
        raise ValidationError("حجم فایل رزومه نباید بیشتر از ۵ مگابایت باشد.")


class Application(models.Model):

    EDUCATION_CHOICES = [
        ("diploma", "دیپلم"),
        ("associate", "کاردانی"),
        ("bachelor", "کارشناسی"),
        ("master", "کارشناسی ارشد"),
        ("phd", "دکتری"),
        ("other", "سایر"),
    ]

    STUDY_STATUS_CHOICES = [
        ("studying", "در حال تحصیل"),
        ("graduated", "فارغ‌التحصیل"),
    ]

    EMPLOYMENT_CHOICES = [
        ("employed", "شاغل"),
        ("unemployed", "بیکار"),
        ("student", "دانشجو"),
        ("freelancer", "آزادکار"),
        ("other", "سایر"),
    ]

    STATUS_CHOICES = [
        ("submitted", "ثبت‌شده"),
        ("reviewing", "در حال بررسی"),
        ("accepted", "پذیرفته‌شده"),
        ("rejected", "ردشده"),
    ]

    tracking_code = models.CharField(
        max_length=12,
        unique=True,
        default=generate_tracking_code,
        editable=False,
    )

    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)

    father_name = models.CharField(
        max_length=100,
        blank=True,
    )

    birth_date = models.DateField(
        null=True,
        blank=True,
    )

    mobile = models.CharField(max_length=15)
    alternative_phone = models.CharField(
        max_length=15,
        blank=True,
    )

    email = models.EmailField(blank=True)

    province = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    address = models.TextField(blank=True)

    education_level = models.CharField(
        max_length=20,
        choices=EDUCATION_CHOICES,
        blank=True,
    )

    field_of_study = models.CharField(
        max_length=150,
        blank=True,
    )

    educational_institution = models.CharField(
        max_length=200,
        blank=True,
    )

    study_status = models.CharField(
        max_length=20,
        choices=STUDY_STATUS_CHOICES,
        blank=True,
    )

    employment_status = models.CharField(
        max_length=20,
        choices=EMPLOYMENT_CHOICES,
        blank=True,
    )

    job_title = models.CharField(
        max_length=150,
        blank=True,
    )

    work_experience = models.TextField(blank=True)
    skills = models.TextField(blank=True)

    volunteer_experience = models.TextField(blank=True)
    previous_organizations = models.TextField(blank=True)
    interested_activities = models.TextField(blank=True)

    consent_accepted = models.BooleanField(default=False)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="submitted",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "درخواست خادم‌یاری"
        verbose_name_plural = "درخواست‌های خادم‌یاری"

    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.tracking_code}"


class Resume(models.Model):

    application = models.OneToOneField(
        Application,
        on_delete=models.CASCADE,
        related_name="resume",
    )

    file = models.FileField(
        upload_to=resume_upload_path,
        validators=[
            FileExtensionValidator(allowed_extensions=["pdf"]),
            validate_resume_size,
        ],
    )

    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField(
        validators=[MaxValueValidator(5 * 1024 * 1024)]
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "رزومه"
        verbose_name_plural = "رزومه‌ها"

    def __str__(self):
        return f"Resume - {self.application.tracking_code}"
