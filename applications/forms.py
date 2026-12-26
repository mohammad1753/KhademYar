from datetime import date
import re

from django import forms
from django.core.exceptions import ValidationError
from django.templatetags.static import static

from .location_data import get_provinces, get_cities_for_province, get_province_id_by_name

from .date_utils import gregorian_to_jalali, jalali_month_length, jalali_to_gregorian
from .models import Application


class BaseApplicationForm(forms.ModelForm):
    """Shared presentation settings for all application steps."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css_class = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs.update({"class": css_class, "dir": "rtl"})
            if isinstance(field.widget, forms.Textarea):
                field.widget.attrs.setdefault("rows", 2)
                field.widget.attrs["data-autogrow"] = "true"


class PersonalInfoForm(BaseApplicationForm):
    birth_date = forms.CharField(
        label="تاریخ تولد",
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control jalali-date-input",
            "placeholder": "مثلاً 1387/07/15",
            "autocomplete": "off",
            "inputmode": "numeric",
            "data-jalali-picker": "true",
            "aria-label": "تاریخ تولد به شمسی",
        }),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound:
            raw = self.initial.get("birth_date")
            if isinstance(raw, str):
                try:
                    raw = date.fromisoformat(raw)
                except ValueError:
                    raw = None
            if isinstance(raw, date):
                year, month, day = gregorian_to_jalali(raw)
                self.initial["birth_date"] = f"{year:04d}/{month:02d}/{day:02d}"

    class Meta:
        model = Application
        fields = ["first_name", "last_name", "father_name", "birth_date"]
        labels = {
            "first_name": "نام",
            "last_name": "نام خانوادگی",
            "father_name": "نام پدر",
        }
        widgets = {
            "first_name": forms.TextInput(attrs={"placeholder": "نام خود را وارد کنید"}),
            "last_name": forms.TextInput(attrs={"placeholder": "نام خانوادگی خود را وارد کنید"}),
            "father_name": forms.TextInput(attrs={"placeholder": "نام پدر"}),
        }

    def clean_birth_date(self):
        raw = (self.cleaned_data.get("birth_date") or "").strip()
        if not raw:
            return None
        raw = raw.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
        raw = raw.replace("-", "/").replace(".", "/")
        parts = re.split(r"[/\s]+", raw)
        if len(parts) != 3:
            raise ValidationError("تاریخ را به‌صورت سال/ماه/روز وارد کنید.")
        try:
            year, month, day = map(int, parts)
            if year < 1700:  # Jalali year
                if not 1 <= month <= 12 or day < 1 or day > jalali_month_length(year, month):
                    raise ValueError("invalid Jalali date")
                return jalali_to_gregorian(year, month, day)
            return date(year, month, day)  # compatibility with ISO/Gregorian input
        except (ValueError, OverflowError):
            raise ValidationError("تاریخ واردشده معتبر نیست.")


class ContactInfoForm(BaseApplicationForm):
    province = forms.ChoiceField(label="استان", choices=[("", "ابتدا استان را انتخاب کنید")])
    city = forms.ChoiceField(label="شهر", choices=[("", "ابتدا استان را انتخاب کنید")])

    class Meta:
        model = Application
        fields = ["mobile", "alternative_phone", "email", "province", "city", "address"]
        labels = {
            "mobile": "شماره تلفن همراه", "alternative_phone": "شماره تماس جایگزین",
            "email": "آدرس ایمیل", "province": "استان", "city": "شهر", "address": "آدرس محل سکونت",
        }
        widgets = {
            "mobile": forms.TextInput(attrs={"placeholder": "مثلاً 09123456789", "inputmode": "tel"}),
            "alternative_phone": forms.TextInput(attrs={"placeholder": "شماره تماس جایگزین (اختیاری)", "inputmode": "tel"}),
            "email": forms.EmailInput(attrs={"placeholder": "example@email.com", "dir": "ltr"}),
            "address": forms.Textarea(attrs={"placeholder": "آدرس محل سکونت خود را وارد کنید"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        provinces = get_provinces()
        self.fields["province"].choices = [("", "استان را انتخاب کنید")] + [
            (item["name"], item["name"]) for item in provinces
        ]
        self.fields["province"].widget.attrs.update({
            "data-location-province": "true",
            "data-cities-url": static("data/cities-filtered.json"),
            "data-provinces-url": static("data/provinces.json"),
        })
        province_name = (
            self.data.get("province") if self.is_bound
            else self.initial.get("province")
        )
        province_id = get_province_id_by_name(province_name) if province_name else None
        city_choices = [("", "شهر را انتخاب کنید")]
        if province_id and self.is_bound:
            city_choices += [(name, name) for name in get_cities_for_province(province_id)]
        elif province_id:
            saved_city = self.initial.get("city")
            if saved_city:
                city_choices.append((saved_city, saved_city))
        self.fields["city"].choices = city_choices
        self.fields["city"].widget.attrs["data-location-city"] = "true"


class EducationInfoForm(BaseApplicationForm):
    class Meta:
        model = Application
        fields = ["education_level", "field_of_study", "educational_institution", "study_status"]
        labels = {
            "education_level": "آخرین مدرک تحصیلی", "field_of_study": "رشته تحصیلی",
            "educational_institution": "نام دانشگاه یا مرکز آموزشی", "study_status": "وضعیت تحصیلی",
        }
        widgets = {
            "education_level": forms.Select(),
            "field_of_study": forms.TextInput(attrs={"placeholder": "مثلاً مهندسی کامپیوتر"}),
            "educational_institution": forms.TextInput(attrs={"placeholder": "نام دانشگاه یا مرکز آموزشی"}),
            "study_status": forms.Select(),
        }


class EmploymentInfoForm(BaseApplicationForm):
    class Meta:
        model = Application
        fields = ["employment_status", "job_title", "work_experience", "skills"]
        labels = {
            "employment_status": "وضعیت اشتغال", "job_title": "عنوان شغلی",
            "work_experience": "سوابق کاری", "skills": "مهارت‌ها و تخصص‌ها",
        }
        widgets = {
            "employment_status": forms.Select(attrs={"data-employment-toggle": "true"}),
            "job_title": forms.TextInput(attrs={"placeholder": "عنوان شغلی فعلی", "data-job-title": "true"}),
            "work_experience": forms.Textarea(attrs={"placeholder": "سوابق و تجربیات کاری خود را شرح دهید"}),
            "skills": forms.Textarea(attrs={"placeholder": "مهارت‌ها و توانایی‌های خود را بنویسید"}),
        }

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("employment_status") == "employed" and not (cleaned.get("job_title") or "").strip():
            self.add_error("job_title", "برای وضعیت اشتغال «شاغل»، وارد کردن عنوان شغلی الزامی است.")
        if cleaned.get("employment_status") != "employed":
            cleaned["job_title"] = ""
        return cleaned


class VolunteerInfoForm(BaseApplicationForm):
    has_sacrifice_background = forms.ChoiceField(
        label="آیا سابقه ایثارگری یا حضور در جبهه در خانواده شما وجود دارد؟",
        choices=[("", "انتخاب کنید"), ("yes", "بله"), ("no", "خیر")],
        widget=forms.Select(attrs={"data-sacrifice-toggle": "true"}),
    )

    class Meta:
        model = Application
        fields = ["has_sacrifice_background", "sacrifice_background_details", "volunteer_experience", "previous_organizations", "interested_activities"]
        labels = {
            "volunteer_experience": "سوابق فعالیت‌های داوطلبانه",
            "sacrifice_background_details": "توضیحات سابقه ایثارگری و جبهه",
            "previous_organizations": "مجموعه‌های محل همکاری",
            "interested_activities": "زمینه موردعلاقه برای همکاری",
        }
        widgets = {
            "volunteer_experience": forms.Textarea(attrs={"placeholder": "درباره فعالیت‌های داوطلبانه و فرهنگی خود توضیح دهید"}),
            "sacrifice_background_details": forms.Textarea(attrs={"placeholder": "در صورت پاسخ بله، توضیحات مربوط را وارد کنید", "data-sacrifice-details": "true"}),
            "previous_organizations": forms.Textarea(attrs={"placeholder": "نام مجموعه‌هایی که قبلاً با آن‌ها همکاری داشته‌اید"}),
            "interested_activities": forms.Select(),
        }

    def clean_has_sacrifice_background(self):
        value = self.cleaned_data.get("has_sacrifice_background")
        if value not in {"yes", "no"}:
            raise ValidationError("لطفاً وضعیت سابقه ایثارگری و جبهه را مشخص کنید.")
        return value == "yes"

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("has_sacrifice_background") and not (cleaned.get("sacrifice_background_details") or "").strip():
            self.add_error("sacrifice_background_details", "لطفاً توضیحات سابقه را وارد کنید.")
        if not cleaned.get("has_sacrifice_background"):
            cleaned["sacrifice_background_details"] = ""
        return cleaned
