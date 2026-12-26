import uuid
from pathlib import Path

from django.conf import settings
from django.db import models
from django.core.validators import (
    FileExtensionValidator,
    MaxValueValidator,
)
from django.core.exceptions import ValidationError


def generate_tracking_code():
    return uuid.uuid4().hex[:12].upper()


def resume_upload_path(instance, filename):
    return f"applications/{instance.application.tracking_code}/resume_{uuid.uuid4().hex}.pdf"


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

    father_name = models.CharField(max_length=100)

    birth_date = models.DateField(null=True, blank=False)

    mobile = models.CharField(max_length=15)
    alternative_phone = models.CharField(
        max_length=15,
        blank=True,
    )

    email = models.EmailField(blank=True)

    province = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    address = models.TextField(blank=False)

    education_level = models.CharField(
        max_length=20,
        choices=EDUCATION_CHOICES,
        blank=False,
    )

    field_of_study = models.CharField(
        max_length=150,
        blank=False,
    )

    educational_institution = models.CharField(
        max_length=200,
        blank=False,
    )

    study_status = models.CharField(
        max_length=20,
        choices=STUDY_STATUS_CHOICES,
        blank=False,
    )

    employment_status = models.CharField(
        max_length=20,
        choices=EMPLOYMENT_CHOICES,
        blank=False,
    )

    job_title = models.CharField(
        max_length=150,
        blank=True,
    )

    work_experience = models.TextField(blank=True)
    skills = models.TextField(blank=True)

    VOLUNTEER_INTEREST_CHOICES = [
        ("security", "انتظامات (خادم‌یاری)"),
        ("support", "پشتیبانی"),
        ("cultural", "فرهنگی"),
    ]

    volunteer_experience = models.TextField(blank=True)
    has_sacrifice_background = models.BooleanField(default=False)
    sacrifice_background_details = models.TextField(blank=True)
    previous_organizations = models.TextField(blank=True)
    interested_activities = models.CharField(
        max_length=20,
        choices=VOLUNTEER_INTEREST_CHOICES,
        blank=False,
    )
    legacy_interested_activities = models.TextField(
        blank=True,
        help_text="مقدار متنی ثبت‌شده در نسخه قدیمی فرم؛ برای حفظ سوابق قبلی.",
    )

    consent_accepted = models.BooleanField(default=False)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="submitted",
    )
    rejection_reason = models.CharField(
        max_length=500,
        blank=True,
        verbose_name="دلیل رد درخواست",
        help_text="ثبت این توضیح هنگام رد درخواست اختیاری است.",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "درخواست خادم‌یاری"
        verbose_name_plural = "درخواست‌های خادم‌یاری"

    def clean(self):
        super().clean()
        errors = {}
        if self.employment_status == "employed" and not (self.job_title or "").strip():
            errors["job_title"] = "برای وضعیت اشتغال «شاغل»، وارد کردن عنوان شغلی الزامی است."
        if self.has_sacrifice_background and not (self.sacrifice_background_details or "").strip():
            errors["sacrifice_background_details"] = "در صورت داشتن سابقه ایثارگری یا جبهه، توضیحات را وارد کنید."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.tracking_code}"


class ApplicationStatusHistory(models.Model):
    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="status_history",
        verbose_name="درخواست",
    )
    previous_status = models.CharField(max_length=20, blank=True, verbose_name="وضعیت قبلی")
    new_status = models.CharField(max_length=20, choices=Application.STATUS_CHOICES, verbose_name="وضعیت جدید")
    reason = models.CharField(max_length=500, blank=True, verbose_name="دلیل رد")
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="application_status_changes", verbose_name="تغییردهنده",
    )
    changed_at = models.DateTimeField(auto_now_add=True, verbose_name="زمان تغییر")

    class Meta:
        ordering = ["-changed_at"]
        verbose_name = "تاریخچه وضعیت درخواست"
        verbose_name_plural = "تاریخچه وضعیت درخواست‌ها"

    def __str__(self):
        return f"{self.application.tracking_code}: {self.get_new_status_display()}"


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


def identity_document_upload_path(instance, filename):
    extension = Path(filename).suffix.lower()
    return f"applications/{instance.application.tracking_code}/{instance.document_type}_{uuid.uuid4().hex}{extension}"


def validate_identity_image(file):
    max_size = 5 * 1024 * 1024
    if file.size > max_size:
        raise ValidationError("حجم هر تصویر نباید بیشتر از ۵ مگابایت باشد.")


class IdentityDocument(models.Model):
    DOCUMENT_TYPES = [
        ("birth_certificate", "تصویر صفحه اول شناسنامه"),
        ("national_card", "تصویر کارت ملی"),
    ]

    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="identity_documents"
    )
    document_type = models.CharField(max_length=30, choices=DOCUMENT_TYPES)
    file = models.FileField(upload_to=identity_document_upload_path, validators=[validate_identity_image])
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField()
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "مدرک هویتی"
        verbose_name_plural = "مدارک هویتی"
        constraints = [
            models.UniqueConstraint(fields=["application", "document_type"], name="unique_identity_document_per_application")
        ]

    def __str__(self):
        return f"{self.get_document_type_display()} - {self.application.tracking_code}"
