from django.db import migrations, models
import django.db.models.deletion
import applications.models


def preserve_legacy_interests(apps, schema_editor):
    Application = apps.get_model("applications", "Application")
    for application in Application.objects.exclude(interested_activities="").iterator():
        application.legacy_interested_activities = application.interested_activities
        application.interested_activities = ""
        application.save(update_fields=["legacy_interested_activities", "interested_activities"])


class Migration(migrations.Migration):
    dependencies = [("applications", "0001_initial")]
    operations = [
        migrations.AddField(
            model_name="application", name="has_sacrifice_background",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="application", name="sacrifice_background_details",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="application", name="legacy_interested_activities",
            field=models.TextField(blank=True, help_text="مقدار متنی ثبت‌شده در نسخه قدیمی فرم؛ برای حفظ سوابق قبلی."),
        ),
        migrations.RunPython(preserve_legacy_interests, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="application", name="interested_activities",
            field=models.CharField(blank=True, choices=[("security", "انتظامات (خادم‌یاری)"), ("support", "پشتیبانی"), ("cultural", "فرهنگی")], max_length=20),
        ),
        migrations.CreateModel(
            name="IdentityDocument",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("document_type", models.CharField(choices=[("birth_certificate", "تصویر صفحه اول شناسنامه"), ("national_card", "تصویر کارت ملی")], max_length=30)),
                ("file", models.FileField(upload_to=applications.models.identity_document_upload_path, validators=[applications.models.validate_identity_image])),
                ("original_filename", models.CharField(max_length=255)),
                ("file_size", models.PositiveIntegerField()),
                ("uploaded_at", models.DateTimeField(auto_now_add=True)),
                ("application", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="identity_documents", to="applications.application")),
            ],
            options={"verbose_name": "مدرک هویتی", "verbose_name_plural": "مدارک هویتی"},
        ),
        migrations.AddConstraint(
            model_name="identitydocument",
            constraint=models.UniqueConstraint(fields=("application", "document_type"), name="unique_identity_document_per_application"),
        ),
    ]
