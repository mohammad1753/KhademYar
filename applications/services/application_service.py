
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction

from applications.models import Application, Resume


class ApplicationService:

    @staticmethod
    def create_application(data, resume_info=None):

        resume_storage_name = None

        try:
            with transaction.atomic():

                application = Application.objects.create(**data)

                if resume_info:
                    temp_path = Path(resume_info["path"]).resolve()

                    temp_dir = (
                        Path(settings.BASE_DIR)
                        / "private_uploads"
                        / "temp"
                    ).resolve()

                    temp_path.relative_to(temp_dir)

                    if not temp_path.is_file():
                        raise ValueError("فایل موقت رزومه پیدا نشد.")

                    content = temp_path.read_bytes()

                    if not content.startswith(b"%PDF-"):
                        raise ValueError("فایل رزومه معتبر نیست.")

                    if len(content) > 5 * 1024 * 1024:
                        raise ValueError("حجم فایل بیش از حد مجاز است.")

                    resume = Resume(
                        application=application,
                        original_filename=resume_info["original_name"],
                        file_size=len(content),
                    )

                    resume.file.save(
                        resume_info["original_name"],
                        ContentFile(content),
                        save=False,
                    )

                    resume_storage_name = resume.file.name
                    resume.save()

                return application

        except Exception:
            if resume_storage_name:
                from django.core.files.storage import default_storage
                default_storage.delete(resume_storage_name)

            raise
