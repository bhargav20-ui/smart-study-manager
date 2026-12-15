from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone

from .models import StudyTask


class RegisterForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "you@example.com",
                "autocomplete": "email",
            }
        ),
    )

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]
        widgets = {
            "username": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Choose a username",
                    "autocomplete": "username",
                }
            ),
        }

    def clean_username(self):
        username = super().clean_username()
        if User.objects.filter(email__iexact=username).exists():
            raise forms.ValidationError("Please choose another username.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget.attrs.update(
            {
                "class": "form-control",
                "placeholder": "Create a password",
                "autocomplete": "new-password",
            }
        )
        self.fields["password2"].widget.attrs.update(
            {
                "class": "form-control",
                "placeholder": "Confirm your password",
                "autocomplete": "new-password",
            }
        )


class StudyTaskForm(forms.ModelForm):
    class Meta:
        model = StudyTask
        fields = [
            "title",
            "subject",
            "description",
            "deadline",
            "priority",
            "estimated_minutes",
        ]
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g. Revise database normalization",
                    "maxlength": 200,
                }
            ),
            "subject": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g. DBMS, DSA, Mathematics",
                    "maxlength": 80,
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "placeholder": "Add notes or a short description (optional)",
                    "rows": 4,
                }
            ),
            "deadline": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "priority": forms.Select(attrs={"class": "form-control"}),
            "estimated_minutes": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g. 45",
                    "min": 5,
                    "max": 600,
                    "step": 5,
                }
            ),
        }
        help_texts = {
            "estimated_minutes": "Optional. Enter 5–600 minutes.",
        }

    def clean_deadline(self):
        deadline = self.cleaned_data.get("deadline")
        if deadline and deadline < timezone.localdate():
            raise forms.ValidationError("Choose today or a future date.")
        return deadline

    def clean_estimated_minutes(self):
        minutes = self.cleaned_data.get("estimated_minutes")
        if minutes is not None and not 5 <= minutes <= 600:
            raise forms.ValidationError("Study time must be between 5 and 600 minutes.")
        return minutes
