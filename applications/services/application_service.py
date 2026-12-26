from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction

from applications.models import Application, Resume, IdentityDocument


class ApplicationService:
    @staticmethod
    def _read_temp_file(info, allowed_prefix=None):
        temp_path = Path(info["path"]).resolve()
        temp_dir = (Path(settings.BASE_DIR) / "private_uploads" / "temp").resolve()
        temp_path.relative_to(temp_dir)
        if not temp_path.is_file():
            raise ValueError("یکی از فایل‌های موقت پیدا نشد.")
        content = temp_path.read_bytes()
        if allowed_prefix and not any(content.startswith(prefix) for prefix in allowed_prefix):
            raise ValueError("محتوای یکی از فایل‌ها معتبر نیست.")
        if len(content) > 5 * 1024 * 1024:
            raise ValueError("حجم یکی از فایل‌ها بیش از حد مجاز است.")
        return content

    @staticmethod
    def create_application(data, resume_info=None, identity_documents=None):
        stored_names = []
        try:
            with transaction.atomic():
                application = Application(**data)
                application.full_clean()
                application.save()

                if resume_info:
                    content = ApplicationService._read_temp_file(resume_info, [b"%PDF-"])
                    resume = Resume(
                        application=application,
                        original_filename=resume_info["original_name"],
                        file_size=len(content),
                    )
                    resume.file.save(resume_info["original_name"], ContentFile(content), save=False)
                    stored_names.append(resume.file.name)
                    resume.save()

                for document_type, info in (identity_documents or {}).items():
                    content = ApplicationService._read_temp_file(
                        info,
                        [b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"RIFF"],
                    )
                    if content.startswith(b"RIFF") and content[8:12] != b"WEBP":
                        raise ValueError("فایل تصویری WEBP معتبر نیست.")
                    document = IdentityDocument(
                        application=application,
                        document_type=document_type,
                        original_filename=info["original_name"],
                        file_size=len(content),
                    )
                    document.file.save(info["original_name"], ContentFile(content), save=False)
                    stored_names.append(document.file.name)
                    document.save()
                return application
        except Exception:
            if stored_names:
                from django.core.files.storage import default_storage
                for name in stored_names:
                    default_storage.delete(name)
            raise
