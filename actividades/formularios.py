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
                  "contacto", "telefono", "tipo_declarado", "beneficiario_declarado", "ingresa_agenda"]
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


class FormularioAsignacion(forms.ModelForm):
    """El Delegado elige destinatario; Actividad valida cargo y período."""

    class Meta:
        model = Actividad
        fields = ["funcionario", "item", "fecha", "descripcion", "accion"]
        widgets = {"fecha": forms.DateInput(attrs={"type": "date"}),
                   "accion": forms.Textarea(attrs={"rows": 2}),
                   "descripcion": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, delegado, **kwargs):
        from .selectores import funcionarios_asignables, items_asignables

        super().__init__(*args, **kwargs)
        self.fields["funcionario"].queryset = funcionarios_asignables(delegado)
        self.fields["item"].queryset = items_asignables(delegado)

    def clean_funcionario(self):
        funcionario = self.cleaned_data.get("funcionario")
        if funcionario:
            from cuentas.models import ausencia_activa
            ausencia = ausencia_activa(funcionario)
            if ausencia:
                raise forms.ValidationError(
                    f"El funcionario {funcionario.get_full_name() or funcionario.email} se encuentra en período de "
                    f"ausencia justificada ({ausencia.get_motivo_display()}) hasta el {ausencia.fecha_fin.strftime('%d/%m/%Y')}. "
                    f"No es posible asignarle actividades."
                )
        return funcionario


class FormularioEntrega(forms.Form):
    """Primera foto de una actividad asignada; sin campos de aprobación."""

    foto = forms.ImageField(
        label="Foto de evidencia", validators=[validar_archivo_evidencia])
    tipo_declarado = forms.ChoiceField(label='Tipo de gestión', choices=Actividad.TIPO_CHOICES, required=True)
    beneficiario_declarado = forms.ChoiceField(label='Beneficiario', choices=Actividad.BENEFICIARIO_CHOICES, required=True)


class FormularioCorreccionSolicitada(forms.ModelForm):
    revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    foto = forms.ImageField(label='Nueva foto (opcional)', required=False, validators=[validar_archivo_evidencia])

    class Meta:
        model = Actividad
        fields = ['descripcion', 'accion', 'contacto', 'telefono', 'tipo_declarado', 'beneficiario_declarado']

    def _update_errors(self, errors):
        from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
        if hasattr(errors, 'error_dict'):
            mapped = {}
            for campo, mensajes in errors.error_dict.items():
                mapped.setdefault(campo if campo in self.fields else NON_FIELD_ERRORS, []).extend(mensajes)
            errors = ValidationError(mapped)
        super()._update_errors(errors)


class FormularioCorregir(forms.Form):
    """Reenvío de la foto de una evidencia rechazada."""

    foto = forms.ImageField(
        label="Nueva foto de evidencia", validators=[validar_archivo_evidencia])