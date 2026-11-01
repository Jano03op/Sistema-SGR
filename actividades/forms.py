"""Formularios compartidos de revisión delegada."""
from django import forms
from .models import Actividad


class RevisionPuntaje(forms.Form):
    revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    tipo = forms.ChoiceField(label='Tipo confirmado', choices=[('', 'Seleccione')] + Actividad.TIPO_CHOICES[1:])
    beneficiario = forms.ChoiceField(label='Beneficiario confirmado', choices=[('', 'Seleccione')] + Actividad.BENEFICIARIO_CHOICES[1:])
    puntuar = forms.ChoiceField(label='Decisión de puntaje', choices=[('si', 'Puntúa'), ('no', 'No puntúa')], widget=forms.RadioSelect)
