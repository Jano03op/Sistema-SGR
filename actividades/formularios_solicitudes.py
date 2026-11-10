"""Scoped forms; operational states never accept client-side approval."""
from django import forms

from cuentas.validadores import Rol
from indicadores.models import Item
from .selectores import funcionarios_asignables, items_asignables
from .solicitudes import Solicitud
from .validadores import validar_archivo_evidencia

ESTADOS_EDITABLES = [
    (valor, etiqueta) for valor, etiqueta in Solicitud.Estado.choices
    if valor in ("ingresado", "pendiente", "en_proceso")]


class FormularioSolicitud(forms.ModelForm):
    class Meta:
        model = Solicitud
        fields = ["funcionario", "item", "descripcion", "contacto", "telefono", "tipo_declarado", "beneficiario_declarado",
                  "junta_vecinos", "territorio", "origen", "area_persona", "fecha_limite", "dependencia"]
        widgets = {"fecha_limite": forms.DateInput(attrs={"type": "date"}),
                   "descripcion": forms.Textarea(attrs={"rows": 3}),
                   "dependencia": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, usuario, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.creador = usuario
        if usuario.rol == Rol.FUNCIONARIO:
            self.fields.pop("funcionario")
            self.instance.funcionario = usuario
            self.fields["item"].queryset = Item.objects.filter(
                activo=True, cargo_id=usuario.cargo_id, delegacion_id=usuario.delegacion_id)
        else:
            self.fields.pop("tipo_declarado")
            self.fields.pop("beneficiario_declarado")
            self.fields["funcionario"].queryset = funcionarios_asignables(usuario)
            self.fields["item"].queryset = items_asignables(usuario)
        self.fields["junta_vecinos"].help_text = "Deje vacío si no pertenece a una junta de vecinos."

    def clean_funcionario(self):
        funcionario = self.cleaned_data.get("funcionario")
        if funcionario and self.instance.creador.rol != Rol.FUNCIONARIO:
            from cuentas.models import ausencia_activa
            ausencia = ausencia_activa(funcionario)
            if ausencia:
                raise forms.ValidationError(
                    f"El funcionario {funcionario.get_full_name() or funcionario.email} se encuentra en período de "
                    f"ausencia justificada ({ausencia.get_motivo_display()}) hasta el {ausencia.fecha_fin.strftime('%d/%m/%Y')}. "
                    f"No es posible asignarle solicitudes."
                )
        return funcionario


class FormularioEstado(forms.Form):
    revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    estado = forms.ChoiceField(label="Nuevo estado", choices=ESTADOS_EDITABLES)
    nota = forms.CharField(label="Avance / dependencia externa", max_length=2000,
                           widget=forms.Textarea(attrs={"rows": 2}), required=False)


class FormularioFoto(forms.Form):
    revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    foto = forms.ImageField(label="Foto del resultado", validators=[validar_archivo_evidencia])
    tipo_declarado = forms.ChoiceField(label="Tipo de gestión", choices=Solicitud._meta.get_field('tipo_declarado').choices, required=False)
    beneficiario_declarado = forms.ChoiceField(label="Beneficiario", choices=Solicitud._meta.get_field('beneficiario_declarado').choices, required=False)

    def __init__(self, *args, solicitud, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in ('tipo_declarado', 'beneficiario_declarado'):
            self.fields[campo].required = not bool(getattr(solicitud, campo))
            self.initial.setdefault(campo, getattr(solicitud, campo))


class FormularioRevision(forms.Form):
    revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    accion = forms.ChoiceField(choices=[("aprobar", "Aprobar"), ("rechazar", "Rechazar")])
    motivo = forms.CharField(max_length=2000, required=False, widget=forms.Textarea)

    def clean(self):
        datos = super().clean()
        if datos.get("accion") == "rechazar" and not datos.get("motivo", "").strip():
            self.add_error("motivo", "El motivo del rechazo es obligatorio.")
        return datos


class FormularioReasignacion(forms.Form):
    revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    funcionario = forms.ModelChoiceField(queryset=None, label="Nuevo responsable")
    item = forms.ModelChoiceField(queryset=None, label="Ítem de la meta")
    nota = forms.CharField(label="Motivo de la reasignación", max_length=2000,
                           widget=forms.Textarea(attrs={"rows": 2}))

    def __init__(self, *args, usuario, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["funcionario"].queryset = funcionarios_asignables(usuario)
        self.fields["item"].queryset = items_asignables(usuario)

    def clean(self):
        datos = super().clean()
        persona, item = datos.get("funcionario"), datos.get("item")
        if persona and item and persona.cargo_id != item.cargo_id:
            self.add_error("item", "El ítem debe corresponder al cargo del nuevo responsable.")
        return datos
