from django import forms
from .models import FelicitacionReclamo


class FelicitacionReclamoForm(forms.ModelForm):
    class Meta:
        model = FelicitacionReclamo
        fields = ('tipo', 'fecha', 'asunto', 'descripcion', 'procedencia')
        widgets = {'fecha': forms.DateInput(attrs={'type': 'date'})}
