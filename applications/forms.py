
from django import forms

from .models import Application


class BaseApplicationForm(forms.ModelForm):
    """
    تنظیمات مشترک فرم‌های درخواست خادم‌یاری
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            field.widget.attrs.update({
                "class": "form-control",
                "dir": "rtl",
            })

            if isinstance(field.widget, forms.Textarea):
                field.widget.attrs["rows"] = 4


class PersonalInfoForm(BaseApplicationForm):

    class Meta:
        model = Application

        fields = [
            "first_name",
            "last_name",
            "father_name",
            "birth_date",
        ]

        labels = {
            "first_name": "نام",
            "last_name": "نام خانوادگی",
            "father_name": "نام پدر",
            "birth_date": "تاریخ تولد",
        }

        widgets = {
            "first_name": forms.TextInput(attrs={
                "placeholder": "نام خود را وارد کنید"
            }),
            "last_name": forms.TextInput(attrs={
                "placeholder": "نام خانوادگی خود را وارد کنید"
            }),
            "father_name": forms.TextInput(attrs={
                "placeholder": "نام پدر"
            }),
            "birth_date": forms.DateInput(attrs={
                "type": "date"
            }),
        }


class ContactInfoForm(BaseApplicationForm):

    class Meta:
        model = Application

        fields = [
            "mobile",
            "alternative_phone",
            "email",
            "province",
            "city",
            "address",
        ]

        labels = {
            "mobile": "شماره تلفن همراه",
            "alternative_phone": "شماره تماس جایگزین",
            "email": "آدرس ایمیل",
            "province": "استان",
            "city": "شهر",
            "address": "آدرس محل سکونت",
        }

        widgets = {
            "mobile": forms.TextInput(attrs={
                "placeholder": "مثلاً 09123456789",
                "inputmode": "tel",
            }),
            "alternative_phone": forms.TextInput(attrs={
                "placeholder": "شماره تماس جایگزین (اختیاری)",
                "inputmode": "tel",
            }),
            "email": forms.EmailInput(attrs={
                "placeholder": "example@email.com",
                "dir": "ltr",
            }),
            "province": forms.TextInput(attrs={
                "placeholder": "استان محل سکونت"
            }),
            "city": forms.TextInput(attrs={
                "placeholder": "شهر محل سکونت"
            }),
            "address": forms.Textarea(attrs={
                "placeholder": "آدرس محل سکونت خود را وارد کنید"
            }),
        }


class EducationInfoForm(BaseApplicationForm):

    class Meta:
        model = Application

        fields = [
            "education_level",
            "field_of_study",
            "educational_institution",
            "study_status",
        ]

        labels = {
            "education_level": "آخرین مدرک تحصیلی",
            "field_of_study": "رشته تحصیلی",
            "educational_institution": "نام دانشگاه یا مرکز آموزشی",
            "study_status": "وضعیت تحصیلی",
        }

        widgets = {
            "education_level": forms.Select(),
            "field_of_study": forms.TextInput(attrs={
                "placeholder": "مثلاً مهندسی کامپیوتر"
            }),
            "educational_institution": forms.TextInput(attrs={
                "placeholder": "نام دانشگاه یا مرکز آموزشی"
            }),
            "study_status": forms.Select(),
        }


class EmploymentInfoForm(BaseApplicationForm):

    class Meta:
        model = Application

        fields = [
            "employment_status",
            "job_title",
            "work_experience",
            "skills",
        ]

        labels = {
            "employment_status": "وضعیت اشتغال",
            "job_title": "عنوان شغلی",
            "work_experience": "سوابق کاری",
            "skills": "مهارت‌ها و تخصص‌ها",
        }

        widgets = {
            "employment_status": forms.Select(),
            "job_title": forms.TextInput(attrs={
                "placeholder": "عنوان شغلی فعلی"
            }),
            "work_experience": forms.Textarea(attrs={
                "placeholder": "سوابق و تجربیات کاری خود را شرح دهید"
            }),
            "skills": forms.Textarea(attrs={
                "placeholder": "مهارت‌ها و توانایی‌های خود را بنویسید"
            }),
        }


class VolunteerInfoForm(BaseApplicationForm):

    class Meta:
        model = Application

        fields = [
            "volunteer_experience",
            "previous_organizations",
            "interested_activities",
        ]

        labels = {
            "volunteer_experience": "سوابق فعالیت‌های داوطلبانه",
            "previous_organizations": "مجموعه‌های محل همکاری",
            "interested_activities": "زمینه‌های موردعلاقه برای فعالیت",
        }

        widgets = {
            "volunteer_experience": forms.Textarea(attrs={
                "placeholder": "درباره فعالیت‌های داوطلبانه و فرهنگی خود توضیح دهید"
            }),
            "previous_organizations": forms.Textarea(attrs={
                "placeholder": "نام مجموعه‌هایی که قبلاً با آن‌ها همکاری داشته‌اید"
            }),
            "interested_activities": forms.Textarea(attrs={
                "placeholder": "در چه زمینه‌هایی علاقه‌مند به فعالیت هستید؟"
            }),
        }
