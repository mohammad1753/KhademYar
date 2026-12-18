
import os
import uuid

from pathlib import Path
from datetime import date

from django.conf import settings
from django.shortcuts import render, redirect
from django.http import Http404
from django.views.decorators.http import require_http_methods
from django.core.exceptions import ValidationError

from .constants import STEPS
from .forms import (
    PersonalInfoForm,
    ContactInfoForm,
    EducationInfoForm,
    EmploymentInfoForm,
    VolunteerInfoForm,
)
from .services.application_service import ApplicationService


FORM_CLASSES = {
    1: PersonalInfoForm,
    2: ContactInfoForm,
    3: EducationInfoForm,
    4: EmploymentInfoForm,
    5: VolunteerInfoForm,
}

SESSION_DATA_KEY = "application_data"
SESSION_COMPLETED_KEY = "application_completed_steps"
SESSION_RESUME_KEY = "application_resume"





def start_application(request):
    request.session.pop(SESSION_DATA_KEY, None)
    request.session.pop(SESSION_COMPLETED_KEY, None)
    request.session.pop(SESSION_RESUME_KEY, None)

    request.session["application_started"] = True
    request.session.modified = True

    return redirect("application_step", step=1)




@require_http_methods(["GET", "POST"])
def application_step(request, step):

    if not request.session.get("application_started"):
        return redirect("application_start")

    if step not in STEPS or step not in FORM_CLASSES:
        raise Http404

    completed = request.session.get(
        SESSION_COMPLETED_KEY, []
    )

    if step > 1 and (step - 1) not in completed:
        return redirect("application_step", step=1)

    if step == 6:
        return redirect("application_resume")

    if step == 7:
        return redirect("application_preview")

    form_class = FORM_CLASSES[step]

    saved_data = request.session.get(
        SESSION_DATA_KEY, {}
    )

    if request.method == "POST":
        form = form_class(request.POST)

        if form.is_valid():

            cleaned_data = form.cleaned_data

            step_data = {}

            for key, value in cleaned_data.items():
                if isinstance(value, date):
                    step_data[key] = value.isoformat()
                else:
                    step_data[key] = value

            saved_data.update(step_data)

            request.session[SESSION_DATA_KEY] = saved_data

            if step not in completed:
                completed.append(step)

            request.session[SESSION_COMPLETED_KEY] = completed
            request.session.modified = True

            return redirect(
                "application_step",
                step=step + 1
            )

    else:
        initial_data = {
            key: value
            for key, value in saved_data.items()
            if key in form_class.base_fields
        }

        form = form_class(initial=initial_data)

    context = {
        "form": form,
        "step": step,
        "total_steps": len(STEPS),
        "step_info": STEPS[step],
    }

    return render(
        request,
        STEPS[step]["template"],
        context
    )



@require_http_methods(["GET", "POST"])
def upload_resume(request):

    if not request.session.get("application_started"):
        return redirect("application_start")

    completed = request.session.get(
        SESSION_COMPLETED_KEY, []
    )

    if 5 not in completed:
        return redirect("application_step", step=1)

    resume_info = request.session.get(
        SESSION_RESUME_KEY
    )

    if request.method == "POST":

        if request.POST.get("action") == "skip":
            request.session.pop(SESSION_RESUME_KEY, None)
            request.session.modified = True

            return redirect("application_preview")

        uploaded_file = request.FILES.get("resume")

        if not uploaded_file:
            return render(
                request,
                STEPS[6]["template"],
                {"error": "لطفاً فایل رزومه را انتخاب کنید."}
            )

        if uploaded_file.size > 5 * 1024 * 1024:
            return render(
                request,
                STEPS[6]["template"],
                {"error": "حداکثر حجم مجاز ۵ مگابایت است."}
            )

        if Path(uploaded_file.name).suffix.lower() != ".pdf":
            return render(
                request,
                STEPS[6]["template"],
                {"error": "فقط فایل PDF مجاز است."}
            )

        # بررسی امضای اولیه فایل PDF
        if uploaded_file.read(5) != b"%PDF-":
            return render(
                request,
                STEPS[6]["template"],
                {"error": "محتوای فایل معتبر نیست."}
            )

        uploaded_file.seek(0)

        temp_dir = Path(settings.BASE_DIR) / "private_uploads" / "temp"
        temp_dir.mkdir(parents=True, exist_ok=True)

        filename = f"{uuid.uuid4().hex}.pdf"
        file_path = temp_dir / filename

        with open(file_path, "wb") as destination:
            for chunk in uploaded_file.chunks():
                destination.write(chunk)

        request.session[SESSION_RESUME_KEY] = {
            "path": str(file_path),
            "original_name": Path(uploaded_file.name).name,
            "size": uploaded_file.size,
        }

        request.session.modified = True

        return redirect("application_preview")

    return render(
        request,
        STEPS[6]["template"],
        {
            "resume": resume_info,
            "step": 6,
            "total_steps": 7,
        }
    )





@require_http_methods(["GET"])
def application_preview(request):

    if not request.session.get("application_started"):
        return redirect("application_start")

    completed = request.session.get(
        SESSION_COMPLETED_KEY, []
    )

    if any(step not in completed for step in range(1, 6)):
        return redirect("application_step", step=1)

    data = request.session.get(SESSION_DATA_KEY, {})

    context = {
        "data": data,
        "resume": request.session.get(SESSION_RESUME_KEY),
        "step": 7,
        "total_steps": 7,
    }

    return render(
        request,
        STEPS[7]["template"],
        context
    )



@require_http_methods(["POST"])
def submit_application(request):

    if not request.session.get("application_started"):
        return redirect("application_start")

    completed = request.session.get(
        SESSION_COMPLETED_KEY, []
    )

    if any(step not in completed for step in range(1, 6)):
        return redirect("application_step", step=1)

    if request.POST.get("consent") != "on":
        data = request.session.get(SESSION_DATA_KEY, {})

        return render(
            request,
            STEPS[7]["template"],
            {
                "data": data,
                "resume": request.session.get(SESSION_RESUME_KEY),
                "error": "برای ثبت درخواست باید با شرایط ثبت اطلاعات موافقت کنید.",
                "step": 7,
                "total_steps": 7,
            }
        )

    data = request.session.get(SESSION_DATA_KEY, {})
    resume_info = request.session.get(SESSION_RESUME_KEY)

    data["consent_accepted"] = True

    if data.get("birth_date"):
        data["birth_date"] = date.fromisoformat(
            data["birth_date"]
        )

    resume_path = resume_info["path"] if resume_info else None

    try:
        application = ApplicationService.create_application(
            data=data,
            resume_info=resume_info,
        )

    except (ValidationError, OSError, ValueError):
        return render(
            request,
            STEPS[7]["template"],
            {
                "data": request.session.get(SESSION_DATA_KEY, {}),
                "resume": resume_info,
                "error": "ثبت درخواست با مشکل مواجه شد. لطفاً دوباره تلاش کنید.",
                "step": 7,
                "total_steps": 7,
            }
        )

    if resume_path and os.path.exists(resume_path):
        os.remove(resume_path)

    tracking_code = application.tracking_code

    request.session.pop(SESSION_DATA_KEY, None)
    request.session.pop(SESSION_COMPLETED_KEY, None)
    request.session.pop(SESSION_RESUME_KEY, None)
    request.session.pop("application_started", None)

    request.session.modified = True

    return render(
        request,
        "applications/success.html",
        {"tracking_code": tracking_code}
    )

