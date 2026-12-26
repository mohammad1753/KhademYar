# Generated for the KhademYar administration improvements.
import django.conf
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("applications", "0003_required_application_fields"),
        migrations.swappable_dependency(django.conf.settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="application",
            name="rejection_reason",
            field=models.CharField(
                blank=True,
                help_text="ثبت این توضیح هنگام رد درخواست اختیاری است.",
                max_length=500,
                verbose_name="دلیل رد درخواست",
            ),
        ),
        migrations.CreateModel(
            name="ApplicationStatusHistory",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("previous_status", models.CharField(blank=True, max_length=20, verbose_name="وضعیت قبلی")),
                ("new_status", models.CharField(choices=[("submitted", "ثبت‌شده"), ("reviewing", "در حال بررسی"), ("accepted", "پذیرفته‌شده"), ("rejected", "ردشده")], max_length=20, verbose_name="وضعیت جدید")),
                ("reason", models.CharField(blank=True, max_length=500, verbose_name="دلیل رد")),
                ("changed_at", models.DateTimeField(auto_now_add=True, verbose_name="زمان تغییر")),
                ("application", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="status_history", to="applications.application", verbose_name="درخواست")),
                ("changed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="application_status_changes", to=django.conf.settings.AUTH_USER_MODEL, verbose_name="تغییردهنده")),
            ],
            options={
                "verbose_name": "تاریخچه وضعیت درخواست",
                "verbose_name_plural": "تاریخچه وضعیت درخواست‌ها",
                "ordering": ["-changed_at"],
            },
        ),
    ]
