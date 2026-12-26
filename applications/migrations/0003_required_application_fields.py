from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("applications", "0002_application_documents_and_volunteer_fields"),
    ]

    operations = [
        migrations.AlterField(
            model_name="application",
            name="father_name",
            field=models.CharField(max_length=100),
        ),
        migrations.AlterField(
            model_name="application",
            name="birth_date",
            field=models.DateField(blank=False, null=True),
        ),
        migrations.AlterField(
            model_name="application",
            name="address",
            field=models.TextField(blank=False),
        ),
        migrations.AlterField(
            model_name="application",
            name="education_level",
            field=models.CharField(
                choices=[
                    ("diploma", "دیپلم"),
                    ("associate", "کاردانی"),
                    ("bachelor", "کارشناسی"),
                    ("master", "کارشناسی ارشد"),
                    ("phd", "دکتری"),
                    ("other", "سایر"),
                ],
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name="application",
            name="field_of_study",
            field=models.CharField(max_length=150),
        ),
        migrations.AlterField(
            model_name="application",
            name="educational_institution",
            field=models.CharField(max_length=200),
        ),
        migrations.AlterField(
            model_name="application",
            name="study_status",
            field=models.CharField(
                choices=[("studying", "در حال تحصیل"), ("graduated", "فارغ‌التحصیل")],
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name="application",
            name="employment_status",
            field=models.CharField(
                choices=[
                    ("employed", "شاغل"),
                    ("unemployed", "بیکار"),
                    ("student", "دانشجو"),
                    ("freelancer", "آزادکار"),
                    ("other", "سایر"),
                ],
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name="application",
            name="interested_activities",
            field=models.CharField(
                choices=[
                    ("security", "انتظامات (خادم‌یاری)"),
                    ("support", "پشتیبانی"),
                    ("cultural", "فرهنگی"),
                ],
                max_length=20,
            ),
        ),
    ]
