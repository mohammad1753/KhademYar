import logging
import uuid
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import DatabaseError
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .constants import STEPS
from .forms import (ContactInfoForm, EducationInfoForm, EmploymentInfoForm,
                    PersonalInfoForm, VolunteerInfoForm)
from .models import Application
from .services.application_service import ApplicationService

logger = logging.getLogger(__name__)

FORM_CLASSES = {
    1: PersonalInfoForm, 2: ContactInfoForm, 3: EducationInfoForm,
    4: EmploymentInfoForm, 5: VolunteerInfoForm,
}
SESSION_DATA_KEY = "application_data"
SESSION_COMPLETED_KEY = "application_completed_steps"
SESSION_RESUME_KEY = "application_resume"


def _remove_temp_resume(resume_info):
    """Delete only files located inside this project's private temp directory."""
    if not resume_info or not resume_info.get("path"):
        return
    temp_dir = (Path(settings.BASE_DIR) / "private_uploads" / "temp").resolve()
    try:
        path = Path(resume_info["path"]).resolve()
        path.relative_to(temp_dir)
        if path.is_file():
            path.unlink()
    except (OSError, ValueError, KeyError):
        logger.warning("Could not clean temporary resume file", exc_info=True)


def _build_preview_context(request, error=None):
    data = request.session.get(SESSION_DATA_KEY, {})
    sections = [
        {"title": "اطلاعات هویتی و شخصی", "step": 1, "fields": [
            ("نام", data.get("first_name")), ("نام خانوادگی", data.get("last_name")),
            ("نام پدر", data.get("father_name")), ("تاریخ تولد", data.get("birth_date")),]},
        {"title": "اطلاعات تماس و محل سکونت", "step": 2, "fields": [
            ("شماره همراه", data.get("mobile")), ("شماره جایگزین", data.get("alternative_phone")),
            ("ایمیل", data.get("email")), ("استان", data.get("province")),
            ("شهر", data.get("city")), ("آدرس", data.get("address")),]},
        {"title": "اطلاعات تحصیلی", "step": 3, "fields": [
            ("مدرک تحصیلی", data.get("education_level")), ("رشته تحصیلی", data.get("field_of_study")),
            ("مرکز آموزشی", data.get("educational_institution")), ("وضعیت تحصیلی", data.get("study_status")),]},
        {"title": "سوابق شغلی و مهارت‌ها", "step": 4, "fields": [
            ("وضعیت اشتغال", data.get("employment_status")), ("عنوان شغلی", data.get("job_title")),
            ("سوابق کاری", data.get("work_experience")), ("مهارت‌ها", data.get("skills")),]},
        {"title": "فعالیت‌های داوطلبانه و فرهنگی", "step": 5, "fields": [
            ("سوابق فعالیت", data.get("volunteer_experience")),
            ("مجموعه‌های همکار", data.get("previous_organizations")),
            ("زمینه‌های موردعلاقه", data.get("interested_activities")),]},
    ]
    choice_labels = {
        "مدرک تحصیلی": dict(Application.EDUCATION_CHOICES),
        "وضعیت تحصیلی": dict(Application.STUDY_STATUS_CHOICES),
        "وضعیت اشتغال": dict(Application.EMPLOYMENT_CHOICES),
    }
    for section in sections:
        formatted = []
        for label, value in section["fields"]:
            if value and label in choice_labels:
                value = choice_labels[label].get(value, value)
            if label == "تاریخ تولد" and value:
                try:
                    from .date_utils import gregorian_to_jalali
                    y, m, d = gregorian_to_jalali(date.fromisoformat(value))
                    value = f"{y:04d}/{m:02d}/{d:02d}"
                except (ValueError, TypeError):
                    pass
            formatted.append((label, value or "ثبت نشده"))
        section["fields"] = formatted
    return {
        "sections": sections,
        "resume": request.session.get(SESSION_RESUME_KEY),
        "step": 7, "total_steps": 7, "step_percent": 100,
        "error": error,
    }


@require_http_methods(["GET"])
def start_application(request):
    _remove_temp_resume(request.session.get(SESSION_RESUME_KEY))
    for key in (SESSION_DATA_KEY, SESSION_COMPLETED_KEY, SESSION_RESUME_KEY):
        request.session.pop(key, None)
    request.session["application_started"] = True
    request.session.modified = True
    return redirect("application_step", step=1)


@require_http_methods(["GET", "POST"])
def application_step(request, step):
    if not request.session.get("application_started"):
        return redirect("application_start")
    if step not in STEPS:
        raise Http404

    completed = request.session.get(SESSION_COMPLETED_KEY, [])
    # Steps 6 and 7 are dedicated views, not entries in FORM_CLASSES.
    if step in (6, 7):
        if 5 not in completed:
            return redirect("application_step", step=1)
        return redirect("application_resume" if step == 6 else "application_preview")

    if step not in FORM_CLASSES:
        raise Http404
    if step > 1 and (step - 1) not in completed:
        return redirect("application_step", step=1)

    form_class = FORM_CLASSES[step]
    saved_data = request.session.get(SESSION_DATA_KEY, {})

    if request.method == "POST":
        form = form_class(request.POST)
        if form.is_valid():
            step_data = {}
            for key, value in form.cleaned_data.items():
                step_data[key] = value.isoformat() if isinstance(value, date) else value
            saved_data.update(step_data)
            request.session[SESSION_DATA_KEY] = saved_data
            if step not in completed:
                completed.append(step)
            request.session[SESSION_COMPLETED_KEY] = completed
            request.session.modified = True
            return redirect("application_step", step=step + 1)
    else:
        initial_data = {key: value for key, value in saved_data.items() if key in form_class.base_fields}
        form = form_class(initial=initial_data)

    context = {
        "form": form, "step": step, "total_steps": 7,
        "step_info": STEPS[step], "step_percent": round((step - 1) * 100 / 7, 2),
    }
    return render(request, STEPS[step]["template"], context)


@require_http_methods(["GET", "POST"])
def upload_resume(request):
    if not request.session.get("application_started"):
        return redirect("application_start")
    completed = request.session.get(SESSION_COMPLETED_KEY, [])
    if 5 not in completed:
        return redirect("application_step", step=1)

    resume_info = request.session.get(SESSION_RESUME_KEY)
    if request.method == "POST":
        if request.POST.get("action") == "skip":
            _remove_temp_resume(resume_info)
            request.session.pop(SESSION_RESUME_KEY, None)
            request.session.modified = True
            return redirect("application_preview")

        uploaded_file = request.FILES.get("resume")
        error = None
        if not uploaded_file:
            error = "لطفاً فایل رزومه را انتخاب کنید."
        elif uploaded_file.size > 5 * 1024 * 1024:
            error = "حداکثر حجم مجاز ۵ مگابایت است."
        elif Path(uploaded_file.name).suffix.lower() != ".pdf":
            error = "فقط فایل PDF مجاز است."
        else:
            if uploaded_file.read(5) != b"%PDF-":
                error = "محتوای فایل معتبر نیست."
            uploaded_file.seek(0)

        if error:
            return render(request, STEPS[6]["template"], {
                "error": error,
                "resume": resume_info, "step": 6,
                "total_steps": 7,
                "step_percent": round((6 - 1) * 100 / 7, 2),
            })

        temp_dir = Path(settings.BASE_DIR) / "private_uploads" / "temp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        file_path = temp_dir / f"{uuid.uuid4().hex}.pdf"
        try:
            with file_path.open("wb") as destination:
                for chunk in uploaded_file.chunks():
                    destination.write(chunk)
        except OSError:
            file_path.unlink(missing_ok=True)
            return render(request, STEPS[6]["template"], {
                "error": "ذخیره فایل با مشکل مواجه شد. دوباره تلاش کنید.",
                "resume": resume_info, "step": 6, "total_steps": 7,
                "step_percent": round((6 - 1) * 100 / 7, 2),
            })

        _remove_temp_resume(resume_info)
        request.session[SESSION_RESUME_KEY] = {
            "path": str(file_path), "original_name": Path(uploaded_file.name).name,
            "size": uploaded_file.size,
        }
        request.session.modified = True
        return redirect("application_preview")

    return render(request, STEPS[6]["template"], {
        "resume": resume_info, "step": 6, "total_steps": 7,
        "step_percent": round((6 - 1) * 100 / 7, 2),
    })


@require_http_methods(["GET"])
def application_preview(request):
    if not request.session.get("application_started"):
        return redirect("application_start")
    completed = request.session.get(SESSION_COMPLETED_KEY, [])
    if any(step not in completed for step in range(1, 6)):
        return redirect("application_step", step=1)
    return render(request, STEPS[7]["template"], _build_preview_context(request))


@require_http_methods(["POST"])
def submit_application(request):
    if not request.session.get("application_started"):
        return redirect("application_start")
    completed = request.session.get(SESSION_COMPLETED_KEY, [])
    if any(step not in completed for step in range(1, 6)):
        return redirect("application_step", step=1)
    if request.POST.get("consent") != "on":
        context = _build_preview_context(request, "برای ثبت درخواست باید با شرایط ثبت اطلاعات موافقت کنید.")
        return render(request, STEPS[7]["template"], context)

    data = request.session.get(SESSION_DATA_KEY, {}).copy()
    resume_info = request.session.get(SESSION_RESUME_KEY)
    data["consent_accepted"] = True
    if data.get("birth_date"):
        data["birth_date"] = date.fromisoformat(data["birth_date"])
    try:
        application = ApplicationService.create_application(data=data, resume_info=resume_info)
    except (ValidationError, OSError, ValueError, DatabaseError):
        logger.exception("Application submission failed")
        return render(request, STEPS[7]["template"], _build_preview_context(
            request, "ثبت درخواست با مشکل مواجه شد. اطلاعات شما حفظ شده است؛ لطفاً دوباره تلاش کنید."
        ))

    _remove_temp_resume(resume_info)
    tracking_code = application.tracking_code
    for key in (SESSION_DATA_KEY, SESSION_COMPLETED_KEY, SESSION_RESUME_KEY, "application_started"):
        request.session.pop(key, None)
    request.session.modified = True
    return render(request, "applications/success.html", {"tracking_code": tracking_code})
