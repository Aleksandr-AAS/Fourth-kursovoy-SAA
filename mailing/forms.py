from django import forms
from django.utils import timezone
from .models import Recipient, Message, Mailing


class RecipientForm(forms.ModelForm):
    class Meta:
        model = Recipient
        fields = ["email", "full_name", "comment"]
        widgets = {
            "email": forms.EmailInput(
                attrs={"class": "form-control", "placeholder": "client@example.com"}
            ),
            "full_name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Иванов Иван Иванович"}
            ),
            "comment": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Дополнительная информация...",
                }
            ),
        }
        labels = {
            "email": "Email",
            "full_name": "Ф.И.О.",
            "comment": "Комментарий",
        }


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ["subject", "body"]
        widgets = {
            "subject": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Тема письма"}
            ),
            "body": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 10,
                    "placeholder": "Текст письма...",
                }
            ),
        }
        labels = {
            "subject": "Тема письма",
            "body": "Тело письма",
        }


class MailingForm(forms.ModelForm):
    class Meta:
        model = Mailing
        fields = ["start_time", "end_time", "message", "recipients"]
        widgets = {
            "start_time": forms.DateTimeInput(
                attrs={"class": "form-control", "type": "datetime-local"}
            ),
            "end_time": forms.DateTimeInput(
                attrs={"class": "form-control", "type": "datetime-local"}
            ),
            "message": forms.Select(attrs={"class": "form-control"}),
            "recipients": forms.SelectMultiple(
                attrs={"class": "form-control", "size": "8"}
            ),
        }
        labels = {
            "start_time": "Дата и время начала",
            "end_time": "Дата и время окончания",
            "message": "Сообщение",
            "recipients": "Получатели",
        }

    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get("start_time")
        end_time = cleaned_data.get("end_time")

        if start_time and end_time:
            if not self.instance.pk and start_time < timezone.now():
                self.add_error("start_time", "Дата начала не может быть в прошлом.")

            if start_time >= end_time:
                self.add_error(
                    "start_time", "Дата начала должна быть раньше даты окончания."
                )
                self.add_error(
                    "end_time", "Дата окончания должна быть позже даты начала."
                )

        return cleaned_data
