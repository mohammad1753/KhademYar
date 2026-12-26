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
FORM_CLASSES = {1: PersonalInfoForm, 2: ContactInfoForm, 3: EducationInfoForm, 4: EmploymentInfoForm, 5: VolunteerInfoForm}
SESSION_DATA_KEY = "application_data"
SESSION_COMPLETED_KEY = "application_completed_steps"
SESSION_RESUME_KEY = "application_resume"
SESSION_DOCUMENTS_KEY = "application_identity_documents"
MAX_UPLOAD_SIZE = 5 * 1024 * 1024


def _remove_temp_file(info):
    if not info or not info.get("path"):
        return
    temp_dir = (Path(settings.BASE_DIR) / "private_uploads" / "temp").resolve()
    try:
        path = Path(info["path"]).resolve()
        path.relative_to(temp_dir)
        if path.is_file():
            path.unlink()
    except (OSError, ValueError, KeyError):
        logger.warning("Could not clean temporary upload", exc_info=True)


def _remove_all_temp_uploads(resume_info, documents):
    _remove_temp_file(resume_info)
    for info in (documents or {}).values():
        _remove_temp_file(info)


def _store_temp_upload(uploaded_file, kind):
    suffix = Path(uploaded_file.name).suffix.lower()
    if uploaded_file.size > MAX_UPLOAD_SIZE:
        raise ValueError("حجم هر فایل نباید بیشتر از ۵ مگابایت باشد.")
    if kind == "resume":
        if suffix != ".pdf" or uploaded_file.read(5) != b"%PDF-":
            uploaded_file.seek(0)
            raise ValueError("رزومه باید یک فایل PDF معتبر باشد.")
        uploaded_file.seek(0)
    else:
        allowed = {".jpg", ".jpeg", ".png", ".webp"}
        if suffix not in allowed:
            raise ValueError("تصویر باید با فرمت JPG، PNG یا WEBP باشد.")
        header = uploaded_file.read(12)
        uploaded_file.seek(0)
        valid = header.startswith(b"\xff\xd8\xff") or header.startswith(b"\x89PNG\r\n\x1a\n") or (header.startswith(b"RIFF") and header[8:12] == b"WEBP")
        if not valid:
            raise ValueError("محتوای فایل تصویری معتبر نیست.")

    temp_dir = Path(settings.BASE_DIR) / "private_uploads" / "temp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    file_path = temp_dir / f"{uuid.uuid4().hex}{suffix}"
    try:
        with file_path.open("wb") as destination:
            for chunk in uploaded_file.chunks():
                destination.write(chunk)
    except OSError:
        file_path.unlink(missing_ok=True)
        raise
    return {"path": str(file_path), "original_name": Path(uploaded_file.name).name, "size": uploaded_file.size}


def _build_preview_context(request, error=None):
    data = request.session.get(SESSION_DATA_KEY, {})
    sections = [
        {"title": "اطلاعات هویتی و شخصی", "step": 1, "fields": [("نام", data.get("first_name")), ("نام خانوادگی", data.get("last_name")), ("نام پدر", data.get("father_name")), ("تاریخ تولد", data.get("birth_date"))]},
        {"title": "اطلاعات تماس و محل سکونت", "step": 2, "fields": [("شماره همراه", data.get("mobile")), ("شماره جایگزین", data.get("alternative_phone")), ("ایمیل", data.get("email")), ("استان", data.get("province")), ("شهر", data.get("city")), ("آدرس", data.get("address"))]},
        {"title": "اطلاعات تحصیلی", "step": 3, "fields": [("مدرک تحصیلی", data.get("education_level")), ("رشته تحصیلی", data.get("field_of_study")), ("مرکز آموزشی", data.get("educational_institution")), ("وضعیت تحصیلی", data.get("study_status"))]},
        {"title": "سوابق شغلی و مهارت‌ها", "step": 4, "fields": [("وضعیت اشتغال", data.get("employment_status")), ("عنوان شغلی", data.get("job_title")), ("سوابق کاری", data.get("work_experience")), ("مهارت‌ها", data.get("skills"))]},
        {"title": "فعالیت‌های داوطلبانه و فرهنگی", "step": 5, "fields": [("سوابق ایثارگری و جبهه", ("بله: " + data.get("sacrifice_background_details", "")) if data.get("has_sacrifice_background") else "خیر"), ("سوابق فعالیت", data.get("volunteer_experience")), ("مجموعه‌های همکار", data.get("previous_organizations")), ("زمینه موردعلاقه", data.get("interested_activities"))]},
    ]
    choice_labels = {
        "مدرک تحصیلی": dict(Application.EDUCATION_CHOICES),
        "وضعیت تحصیلی": dict(Application.STUDY_STATUS_CHOICES),
        "وضعیت اشتغال": dict(Application.EMPLOYMENT_CHOICES),
        "زمینه موردعلاقه": dict(Application.VOLUNTEER_INTEREST_CHOICES),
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
    docs = request.session.get(SESSION_DOCUMENTS_KEY, {})
    return {"sections": sections, "resume": request.session.get(SESSION_RESUME_KEY), "identity_documents": docs,
            "step": 7, "total_steps": 7, "step_percent": 100, "error": error}


@require_http_methods(["GET"])
def start_application(request):
    _remove_all_temp_uploads(request.session.get(SESSION_RESUME_KEY), request.session.get(SESSION_DOCUMENTS_KEY, {}))
    for key in (SESSION_DATA_KEY, SESSION_COMPLETED_KEY, SESSION_RESUME_KEY, SESSION_DOCUMENTS_KEY):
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
            step_data = {key: value.isoformat() if isinstance(value, date) else value for key, value in form.cleaned_data.items()}
            saved_data.update(step_data)
            request.session[SESSION_DATA_KEY] = saved_data
            if step not in completed:
                completed.append(step)
            request.session[SESSION_COMPLETED_KEY] = completed
            request.session.modified = True
            return redirect("application_step", step=step + 1)
    else:
        initial_data = {key: value for key, value in saved_data.items() if key in form_class.base_fields}
        if step == 5 and "has_sacrifice_background" in initial_data:
            initial_data["has_sacrifice_background"] = "yes" if initial_data["has_sacrifice_background"] else "no"
        form = form_class(initial=initial_data)
    return render(request, STEPS[step]["template"], {"form": form, "step": step, "total_steps": 7,
                  "step_info": STEPS[step], "step_percent": round((step - 1) * 100 / 7, 2)})


@require_http_methods(["GET", "POST"])
def upload_resume(request):
    if not request.session.get("application_started"):
        return redirect("application_start")
    if 5 not in request.session.get(SESSION_COMPLETED_KEY, []):
        return redirect("application_step", step=1)

    resume_info = request.session.get(SESSION_RESUME_KEY)
    documents = request.session.get(SESSION_DOCUMENTS_KEY, {})
    error = None
    if request.method == "POST":
        updated_resume = resume_info
        updated_documents = dict(documents)
        newly_staged = []
        try:
            if request.FILES.get("resume"):
                updated_resume = _store_temp_upload(request.FILES["resume"], "resume")
                if updated_resume != resume_info:
                    newly_staged.append(updated_resume)
            for field_name in ("birth_certificate", "national_card"):
                if request.FILES.get(field_name):
                    updated_documents[field_name] = _store_temp_upload(request.FILES[field_name], "image")
                    newly_staged.append(updated_documents[field_name])
            if not updated_documents:
                raise ValueError("بارگذاری حداقل یکی از تصاویر شناسنامه یا کارت ملی الزامی است.")
        except ValueError as exc:
            for staged in newly_staged:
                _remove_temp_file(staged)
            error = str(exc)
        except OSError:
            for staged in newly_staged:
                _remove_temp_file(staged)
            error = "ذخیره فایل با مشکل مواجه شد. دوباره تلاش کنید."

        if error:
            context = {"error": error, "resume": resume_info, "identity_documents": documents,
                       "step": 6, "total_steps": 7, "step_percent": round(5 * 100 / 7, 2)}
            return render(request, STEPS[6]["template"], context)

        if updated_resume != resume_info:
            _remove_temp_file(resume_info)
        for key, new_info in updated_documents.items():
            if key in documents and new_info != documents[key]:
                _remove_temp_file(documents[key])
        request.session[SESSION_RESUME_KEY] = updated_resume
        request.session[SESSION_DOCUMENTS_KEY] = updated_documents
        request.session.modified = True
        return redirect("application_preview")

    return render(request, STEPS[6]["template"], {"resume": resume_info, "identity_documents": documents,
                  "step": 6, "total_steps": 7, "step_percent": round(5 * 100 / 7, 2)})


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
        return render(request, STEPS[7]["template"], _build_preview_context(request, "برای ثبت درخواست باید با شرایط ثبت اطلاعات موافقت کنید."))

    data = request.session.get(SESSION_DATA_KEY, {}).copy()
    resume_info = request.session.get(SESSION_RESUME_KEY)
    identity_documents = request.session.get(SESSION_DOCUMENTS_KEY, {})
    if not identity_documents:
        return render(request, STEPS[7]["template"], _build_preview_context(request, "بارگذاری حداقل یکی از مدارک هویتی الزامی است."))
    data["consent_accepted"] = True
    if data.get("birth_date"):
        data["birth_date"] = date.fromisoformat(data["birth_date"])
    try:
        application = ApplicationService.create_application(data=data, resume_info=resume_info, identity_documents=identity_documents)
    except (ValidationError, OSError, ValueError, DatabaseError):
        logger.exception("Application submission failed")
        return render(request, STEPS[7]["template"], _build_preview_context(request, "ثبت درخواست با مشکل مواجه شد. اطلاعات شما حفظ شده است؛ لطفاً دوباره تلاش کنید."))

    _remove_all_temp_uploads(resume_info, identity_documents)
    tracking_code = application.tracking_code
    for key in (SESSION_DATA_KEY, SESSION_COMPLETED_KEY, SESSION_RESUME_KEY, SESSION_DOCUMENTS_KEY, "application_started"):
        request.session.pop(key, None)
    request.session.modified = True
    return render(request, "applications/success.html", {"tracking_code": tracking_code})
