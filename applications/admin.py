import mimetypes
from pathlib import Path

from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404, HttpResponseRedirect, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from .models import Application, ApplicationStatusHistory, IdentityDocument, Resume


IDENTITY_FIELDS = (
    "first_name", "last_name", "father_name", "birth_date",
    "mobile", "alternative_phone", "email",
    "province", "city", "address",
)


class ApplicationStatusFilter(admin.SimpleListFilter):
    title = "وضعیت درخواست"
    parameter_name = "application_status"

    def lookups(self, request, model_admin):
        return (
            ("pending", "در انتظار بررسی"),
            ("accepted", "تأییدشده"),
            ("rejected", "ردشده"),
        )

    def queryset(self, request, queryset):
        if self.value() == "pending":
            return queryset.filter(status__in=("submitted", "reviewing"))
        if self.value() in ("accepted", "rejected"):
            return queryset.filter(status=self.value())
        return queryset


class ReadOnlyFileInlineMixin:
    extra = 0
    can_delete = False
    show_change_link = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class ResumeInline(ReadOnlyFileInlineMixin, admin.StackedInline):
    model = Resume
    fields = ("download_file", "original_filename", "file_size", "uploaded_at")
    readonly_fields = fields
    verbose_name = "رزومه پیوست‌شده"
    verbose_name_plural = "رزومه"

    @admin.display(description="فایل")
    def download_file(self, obj):
        if not obj or not obj.pk:
            return "—"
        url = reverse("admin:applications_application_download_file",
                      args=(obj.application_id, "resume", obj.pk))
        return format_html('<a class="ky-file-link" href="{}">دانلود رزومه</a>', url)


class IdentityDocumentInline(ReadOnlyFileInlineMixin, admin.TabularInline):
    model = IdentityDocument
    fields = ("document_type", "download_file", "original_filename", "file_size", "uploaded_at")
    readonly_fields = fields
    verbose_name = "مدرک هویتی"
    verbose_name_plural = "مدارک هویتی"

    @admin.display(description="فایل")
    def download_file(self, obj):
        if not obj or not obj.pk:
            return "—"
        url = reverse("admin:applications_application_download_file",
                      args=(obj.application_id, "identity", obj.pk))
        return format_html('<a class="ky-file-link" href="{}">دانلود مدرک</a>', url)


class StatusHistoryInline(ReadOnlyFileInlineMixin, admin.TabularInline):
    model = ApplicationStatusHistory
    fields = ("previous_status", "new_status", "reason", "changed_by", "changed_at")
    readonly_fields = fields
    verbose_name = "تغییر وضعیت"
    verbose_name_plural = "تاریخچه تغییر وضعیت‌ها"


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    change_list_template = "admin/applications/application/change_list.html"
    change_form_template = "admin/applications/application/change_form.html"

    list_display = (
        "tracking_code", "full_name", "mobile", "province", "city",
        "interested_activities", "status_badge", "created_at", "row_actions",
    )
    list_filter = (ApplicationStatusFilter, "province", "interested_activities",
                   "employment_status", "created_at")
    search_fields = ("tracking_code", "first_name", "last_name", "father_name", "mobile")
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    list_per_page = 25
    inlines = (IdentityDocumentInline, ResumeInline, StatusHistoryInline)
    actions = ("mark_reviewing", "mark_accepted")
    readonly_fields = (
        "tracking_code", "created_at", "updated_at", "consent_accepted",
        "legacy_interested_activities", "status", "rejection_reason",
    )

    fieldsets = (
        ("اطلاعات پرونده", {"fields": ("tracking_code", "status", "rejection_reason", "created_at", "updated_at")}),
        ("اطلاعات هویتی و تماس", {"fields": IDENTITY_FIELDS}),
        ("اطلاعات تحصیلی", {"fields": ("education_level", "field_of_study", "educational_institution", "study_status")}),
        ("سوابق شغلی", {"fields": ("employment_status", "job_title", "work_experience", "skills")}),
        ("فعالیت و همکاری", {"fields": ("has_sacrifice_background", "sacrifice_background_details",
            "volunteer_experience", "previous_organizations", "interested_activities",
            "legacy_interested_activities")}),
        ("تأیید اطلاعات", {"fields": ("consent_accepted",)}),
    )

    class Media:
        css = {"all": ("admin/css/khademyar-admin.css",)}
        js = ("admin/js/khademyar-admin.js",)

    def has_add_permission(self, request):
        # New applications must come through the public application workflow.
        return request.user.is_superuser and super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        # Prevent accidental deletion of submitted applications by staff reviewers.
        return request.user.is_superuser and super().has_delete_permission(request, obj)

    def get_list_display(self, request):
        fields = list(super().get_list_display(request))
        if not self.has_change_permission(request):
            fields.remove("row_actions")
        return fields

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context["ky_counts"] = {
            "pending": Application.objects.filter(status__in=("submitted", "reviewing")).count(),
            "accepted": Application.objects.filter(status="accepted").count(),
            "rejected": Application.objects.filter(status="rejected").count(),
            "all": Application.objects.count(),
        }
        return super().changelist_view(request, extra_context=extra_context)

    @admin.display(description="نام متقاضی", ordering="last_name")
    def full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}"

    @admin.display(description="وضعیت")
    def status_badge(self, obj):
        labels = {
            "submitted": ("ثبت‌شده", "pending"),
            "reviewing": ("در حال بررسی", "reviewing"),
            "accepted": ("پذیرفته‌شده", "accepted"),
            "rejected": ("ردشده", "rejected"),
        }
        label, css = labels.get(obj.status, (obj.status, "pending"))
        return format_html('<span class="ky-status ky-status-{}">{}</span>', css, label)

    @admin.display(description="اقدام")
    def row_actions(self, obj):
        if obj.status not in ("submitted", "reviewing"):
            return format_html('<a class="ky-open-link" href="{}">مشاهده پرونده</a>',
                               reverse("admin:applications_application_change", args=(obj.pk,)))
        return format_html(
            '<div class="ky-row-actions">'
            '<a class="ky-open-link" href="{}">جزئیات</a>'
            '<button type="button" class="ky-row-action ky-approve" data-url="{}" data-status="accepted">تأیید</button>'
            '<button type="button" class="ky-row-action ky-reject" data-url="{}" data-status="rejected">رد</button>'
            '</div>',
            reverse("admin:applications_application_change", args=(obj.pk,)),
            reverse("admin:applications_application_set_status", args=(obj.pk,)),
            reverse("admin:applications_application_set_status", args=(obj.pk,)),
        )

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if not request.user.is_superuser:
            fields.extend(field for field in IDENTITY_FIELDS if field not in fields)
        return fields

    def save_model(self, request, obj, form, change):
        # Defense in depth: ordinary staff can never alter identity/contact data,
        # even if a crafted POST attempts to submit those fields.
        if change and not request.user.is_superuser:
            original = Application.objects.get(pk=obj.pk)
            for field in IDENTITY_FIELDS:
                setattr(obj, field, getattr(original, field))
        super().save_model(request, obj, form, change)

    @admin.action(description="انتقال درخواست‌های انتخاب‌شده به «در حال بررسی»")
    def mark_reviewing(self, request, queryset):
        updated = 0
        for application in queryset.exclude(status__in=("accepted", "rejected")):
            previous = application.status
            application.status = "reviewing"
            application.rejection_reason = ""
            application.save(update_fields=("status", "rejection_reason", "updated_at"))
            ApplicationStatusHistory.objects.create(
                application=application, previous_status=previous,
                new_status="reviewing", changed_by=request.user,
            )
            updated += 1
        self.message_user(request, f"{updated} درخواست به وضعیت «در حال بررسی» منتقل شد.", messages.SUCCESS)

    @admin.action(description="تأیید درخواست‌های انتخاب‌شده")
    def mark_accepted(self, request, queryset):
        updated = 0
        for application in queryset.exclude(status="rejected"):
            previous = application.status
            application.status = "accepted"
            application.rejection_reason = ""
            application.save(update_fields=("status", "rejection_reason", "updated_at"))
            ApplicationStatusHistory.objects.create(
                application=application, previous_status=previous,
                new_status="accepted", changed_by=request.user,
            )
            updated += 1
        self.message_user(request, f"{updated} درخواست تأیید شد.", messages.SUCCESS)

    def get_urls(self):
        custom_urls = [
            path("<int:object_id>/set-status/",
                 self.admin_site.admin_view(self.set_status),
                 name="applications_application_set_status"),
            path("<int:object_id>/download/<str:kind>/<int:file_id>/",
                 self.admin_site.admin_view(self.download_file),
                 name="applications_application_download_file"),
        ]
        return custom_urls + super().get_urls()

    def set_status(self, request, object_id):
        if request.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        application = get_object_or_404(Application, pk=object_id)
        if not self.has_change_permission(request, application):
            raise PermissionDenied
        status = request.POST.get("status")
        if status not in {"reviewing", "accepted", "rejected"}:
            raise Http404
        reason = (request.POST.get("rejection_reason") or "").strip()[:500]
        previous_status = application.status
        application.status = status
        application.rejection_reason = reason if status == "rejected" else ""
        application.save(update_fields=("status", "rejection_reason", "updated_at"))
        if previous_status != status or (status == "rejected" and reason):
            ApplicationStatusHistory.objects.create(
                application=application,
                previous_status=previous_status,
                new_status=status,
                reason=application.rejection_reason,
                changed_by=request.user,
            )
        self.log_change(
            request,
            application,
            f"وضعیت درخواست به «{label}» تغییر کرد."
        )
        label = dict(Application.STATUS_CHOICES).get(status, status)
        self.message_user(request, f"وضعیت درخواست به «{label}» تغییر کرد.", messages.SUCCESS)
        
        referer = request.META.get("HTTP_REFERER", "")
        changelist = reverse("admin:applications_application_changelist")
        if referer and url_has_allowed_host_and_scheme(
            referer, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            return HttpResponseRedirect(referer)
        return HttpResponseRedirect(changelist)

    def download_file(self, request, object_id, kind, file_id):
        application = get_object_or_404(Application, pk=object_id)
        if not self.has_view_permission(request, application):
            raise PermissionDenied
        if kind == "resume":
            document = get_object_or_404(Resume, pk=file_id, application=application)
        elif kind == "identity":
            document = get_object_or_404(IdentityDocument, pk=file_id, application=application)
        else:
            raise Http404
        if not document.file:
            raise Http404
        try:
            file_handle = document.file.open("rb")
        except (OSError, ValueError):
            raise Http404
        content_type, _ = mimetypes.guess_type(document.original_filename)
        response = FileResponse(file_handle, as_attachment=True,
            filename=Path(document.original_filename).name,
            content_type=content_type or "application/octet-stream")
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response
