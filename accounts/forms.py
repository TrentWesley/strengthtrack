from django import forms
from django.contrib.auth.forms import BaseUserCreationForm

from .models import User, normalize_email


class RegistrationForm(BaseUserCreationForm):
    """Sign up with an email address and a password (entered twice)."""

    class Meta:
        model = User
        fields = ("email",)

    def clean_email(self):
        # Lowercase before the uniqueness check, so "Trent@x.com" matches "trent@x.com".
        return normalize_email(self.cleaned_data["email"])


class DeleteAccountForm(forms.Form):
    """Confirms account deletion by asking for the current password."""

    password = forms.CharField(
        label="Password", strip=False, widget=forms.PasswordInput
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_password(self):
        password = self.cleaned_data["password"]
        if not self.user.check_password(password):
            raise forms.ValidationError("That password is incorrect.")
        return password
