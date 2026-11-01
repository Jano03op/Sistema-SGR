"""Formularios compartidos de revisión delegada."""
from django import forms
from .models import Actividad


class RevisionPuntaje(forms.Form):
    # Los criterios pueden estar en detalles cerrados: validar en el servidor
    # permite abrirlos con errores en lugar de bloquear el envío del navegador.
    use_required_attribute = False

    revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    tipo = forms.ChoiceField(label='Tipo de gestión (obligatorio)', choices=[('', 'Seleccione')] + Actividad.TIPO_CHOICES[1:])
    beneficiario = forms.ChoiceField(label='Persona atendida (obligatorio)', choices=[('', 'Seleccione')] + Actividad.BENEFICIARIO_CHOICES[1:])
    puntuar = forms.ChoiceField(label='Decisión de puntaje', choices=[('si', 'Puntúa'), ('no', 'No puntúa')], widget=forms.RadioSelect)
