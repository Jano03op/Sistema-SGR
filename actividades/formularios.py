"""Formularios de Actividades."""

from django import forms

from indicadores.models import Item

from .models import Actividad
from .validadores import validar_archivo_evidencia


class FormularioActividad(forms.ModelForm):
    """Registro de una actividad con su foto de evidencia."""

    foto = forms.ImageField(
        label="Foto de evidencia", validators=[validar_archivo_evidencia])

    class Meta:
        model = Actividad
        fields = ["fecha", "item", "descripcion", "accion",
                  "contacto", "telefono", "ingresa_agenda"]
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}),
            "descripcion": forms.Textarea(attrs={"rows": 3}),
            "accion": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, funcionario, **kwargs):
        super().__init__(*args, **kwargs)
        # El funcionario viene de la sesión, nunca del formulario.
        self.instance.funcionario = funcionario
        # Solo se ofrecen los ítems de su cargo y su delegación.
        self.fields["item"].queryset = Item.objects.filter(
            activo=True,
            cargo_id=funcionario.cargo_id,
            delegacion_id=funcionario.delegacion_id,
        )


class FormularioCorregir(forms.Form):
    """Reenvío de la foto de una evidencia rechazada."""

    foto = forms.ImageField(
        label="Nueva foto de evidencia", validators=[validar_archivo_evidencia])