"""Formulario de acceso compatible con la autenticación estándar de Django."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm


class FormularioDeAcceso(AuthenticationForm):
    username = forms.CharField(
        label="Correo electrónico", max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "username", "autofocus": True}),
        error_messages={"required": "Este campo es obligatorio."},
    )
    password = forms.CharField(
        label="Contraseña", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
        error_messages={"required": "Este campo es obligatorio."},
    )
    error_messages = {
        "invalid_login": "El correo o la contraseña no son válidos.",
        "inactive": "El correo o la contraseña no son válidos.",
    }

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()
