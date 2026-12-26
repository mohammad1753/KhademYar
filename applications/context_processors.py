
from django.contrib.admin.models import LogEntry

from .models import Application


def admin_dashboard(request):
    # فقط در صفحه اصلی پنل اطلاعات داشبورد را دریافت کن.
    if request.path != "/admin/":
        return {}

    return {
        "ky_dashboard": {
            "total": Application.objects.count(),

            "accepted": Application.objects.filter(
                status="accepted"
            ).count(),

            "rejected": Application.objects.filter(
                status="rejected"
            ).count(),

            "pending": Application.objects.filter(
                status__in=("submitted", "reviewing")
            ).count(),
        },

        "ky_recent_actions": (
            LogEntry.objects
            .select_related("user", "content_type")
            .order_by("-action_time")[:10]
        ),
    }
