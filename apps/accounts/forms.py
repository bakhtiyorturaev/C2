from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import User


class LoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={"class": "form-control"}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"class": "form-control"}))


class UserUpdateForm(forms.ModelForm):
    current_password = forms.CharField(
        required=False,
        strip=False,
        label="Joriy parol",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Joriy parol",
                "autocomplete": "current-password",
            }
        ),
    )
    new_password1 = forms.CharField(
        required=False,
        strip=False,
        label="Yangi parol",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Yangi parol",
                "autocomplete": "new-password",
            }
        ),
    )

    class Meta:
        model = User
        fields = ["email", "phone"]
        widgets = {
            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Email manzil",
                    "autocomplete": "email",
                }
            ),
            "phone": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Telefon raqami",
                    "autocomplete": "tel",
                }
            ),
        }

    def clean(self):
        cleaned_data = super().clean()
        current_password = cleaned_data.get("current_password") or ""
        new_password1 = cleaned_data.get("new_password1") or ""

        if not any([current_password, new_password1]):
            return cleaned_data

        if not current_password:
            self.add_error("current_password", "Joriy parolni kiriting.")
        elif not self.instance.check_password(current_password):
            self.add_error("current_password", "Joriy parol noto'g'ri.")

        if not new_password1:
            self.add_error("new_password1", "Yangi parolni kiriting.")
        elif len(new_password1) < 6:
            self.add_error("new_password1", "Parol kamida 6 ta belgidan iborat bo'lishi kerak.")

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        new_password = self.cleaned_data.get("new_password1")

        if new_password:
            user.set_password(new_password)

        if commit:
            user.save()

        return user
