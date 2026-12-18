
from django.urls import path

from . import views


urlpatterns = [
    path(
        "start/",
        views.start_application,
        name="application_start",
    ),

    path(
        "step/<int:step>/",
        views.application_step,
        name="application_step",
    ),

    path(
        "resume/",
        views.upload_resume,
        name="application_resume",
    ),

    path(
        "preview/",
        views.application_preview,
        name="application_preview",
    ),

    path(
        "submit/",
        views.submit_application,
        name="application_submit",
    ),
]
