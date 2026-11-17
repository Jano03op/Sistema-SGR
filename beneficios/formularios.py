"""Alta de una inscripción de beneficio (S1-S3, S5, S10) y los formularios del
detalle: asignación al Funcionario (T3a) y confirmación del punto (T4b).

El formulario no escribe un RUT en la inscripción: lo usa para resolver el
menor en el maestro compartido ``Persona`` y, si no existe, lo crea con su
nombre (S10, RN-24). La delegación del Delegado se fija desde su cuenta y no
puede cambiarse desde el POST (RN-17).
"""

from django import forms
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from cuentas.models import Usuario
from cuentas.validadores import Rol, normalizar_nombre
from indicadores.models import Item
from organizacion.models import Delegacion, OrganizacionComunitaria, Persona
from organizacion.validadores import normalizar_rut

from . import duplicados
from .asignaciones import funcionarios_asignables
from .models import Festividad, Inscripcion, RangoEdad, TramoRSH
from .puntajes import items_confirmables


class FormularioInscripcion(forms.ModelForm):
    """Datos del formulario original, con catálogos cerrados y RUT validado."""

    rut = forms.CharField(
        label='RUT del menor', max_length=12,
        error_messages={'required': 'El RUT es obligatorio.'},
        help_text='Se normaliza sin puntos y con guion. Si ya está en el maestro '
                  'de personas se reutiliza el registro, sin duplicarlo.')
    nombre = forms.CharField(
        label='Nombre del menor', max_length=150,
        error_messages={'required': 'El nombre es obligatorio.'},
        help_text='Solo se usa si el RUT todavía no existe en el maestro de personas.')

    class Meta:
        model = Inscripcion
        fields = ('festividad', 'delegacion', 'rango_edad', 'genero', 'folio_rsh',
                  'tramo_rsh', 'agrupacion', 'telefono', 'correo')
        labels = {
            'folio_rsh': 'Folio de la cartola RSH',
            'agrupacion': 'JJ.VV. o agrupación que solicita',
            'correo': 'Correo de quien registra',
        }
        help_texts = {
            'festividad': 'Solo se inscribe dentro de su ventana y con la festividad activa.',
            'agrupacion': 'Debe pertenecer a la misma delegación de la inscripción.',
            'telefono': 'Nueve dígitos, comenzando con 9.',
        }

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        self.actor = actor
        self.persona_existente = None
        # El alta rechazada deja constancia del intento (RN-01): el RUT ya
        # normalizado y la marca del duplicado quedan disponibles para la vista.
        self.rut_normalizado = ''
        self.duplicado_detectado = False
        self.fields['festividad'].queryset = (
            Festividad.objects.filter(activa=True).order_by('-anio', 'nombre'))
        self.fields['rango_edad'].queryset = RangoEdad.objects.filter(activo=True)
        self.fields['tramo_rsh'].queryset = TramoRSH.objects.filter(activo=True)
        self.fields['agrupacion'].queryset = OrganizacionComunitaria.objects.order_by('nombre')
        self.fields['delegacion'].queryset = Delegacion.objects.filter(
            activa=True).order_by('nombre')
        self.fields['telefono'].error_messages['max_length'] = (
            'Ingrese un teléfono de nueve dígitos que comience con 9.')
        if actor.rol == Rol.DELEGADO:
            # La delegación responsable no se elige: es la del delegado que inscribe.
            self.fields.pop('delegacion')
            self.instance.delegacion = actor.delegacion
        self.order_fields(['festividad', 'delegacion', 'rut', 'nombre', 'rango_edad',
                           'genero', 'folio_rsh', 'tramo_rsh', 'agrupacion',
                           'telefono', 'correo'])

    def clean_rut(self):
        try:
            self.rut_normalizado = normalizar_rut(self.cleaned_data['rut'])
        except ValidationError as error:
            raise forms.ValidationError(error.messages) from None
        return self.rut_normalizado

    def clean_nombre(self):
        try:
            return normalizar_nombre(self.cleaned_data['nombre'])
        except ValidationError as error:
            raise forms.ValidationError(error.messages) from None

    def clean(self):
        datos = super().clean()
        rut = datos.get('rut')
        festividad = datos.get('festividad')
        if rut and festividad:
            self.persona_existente = Persona.buscar_por_rut(rut)
            if duplicados.inscripcion_de(festividad, self.persona_existente) is not None:
                self.duplicado_detectado = True
                self.add_error('rut', 'RUT ya ingresado.')
        return datos

    def guardar(self, *, actor):
        """Crea o reutiliza la persona y registra la inscripción en una transacción."""
        datos = self.cleaned_data
        with transaction.atomic():
            persona = Persona.buscar_por_rut(datos['rut'])
            if persona is None:
                try:
                    with transaction.atomic():
                        persona = Persona(rut=datos['rut'], nombre=datos['nombre'])
                        persona.save(actor=actor)
                except (IntegrityError, ValidationError):
                    # Otra alta simultánea del mismo RUT: se reutiliza la que ganó.
                    persona = Persona.buscar_por_rut(datos['rut'])
                    if persona is None:
                        raise
            inscripcion = self.instance
            inscripcion.persona = persona
            if actor.rol == Rol.DELEGADO:
                inscripcion.delegacion = actor.delegacion
            inscripcion.creado_por = actor
            inscripcion.save()
            return inscripcion


class FormularioAsignacion(forms.Form):
    """Asignación de la inscripción a un Funcionario de la misma delegación (RN-18)."""

    funcionario = forms.ModelChoiceField(
        queryset=Usuario.objects.none(), label='Funcionario asignado',
        empty_label='Seleccione un funcionario',
        error_messages={
            'required': 'Seleccione un funcionario de su delegación.',
            'invalid_choice': 'Seleccione un Funcionario activo de su delegación.',
        })

    def __init__(self, *args, inscripcion, **kwargs):
        super().__init__(*args, **kwargs)
        self.inscripcion = inscripcion
        # Solo se ofrecen los destinatarios válidos: el POST por URL directa con
        # otro usuario no encuentra elección y se rechaza en el servidor.
        self.fields['funcionario'].queryset = funcionarios_asignables(
            inscripcion.delegacion)
        if inscripcion.funcionario_asignado_id:
            self.fields['funcionario'].initial = inscripcion.funcionario_asignado_id


class FormularioConfirmacionPuntaje(forms.Form):
    """Ítem con el que el Delegado confirma el punto del beneficio (S4, RN-14).

    El selector ofrece solo los ítems activos de la delegación y del cargo del
    Funcionario asignado: confirmar con otro ítem no es una elección que exista,
    así que el POST por URL directa no lo encuentra y el servicio lo rechaza.
    """

    item = forms.ModelChoiceField(
        queryset=Item.objects.none(), label='Ítem del puntaje',
        empty_label='Seleccione un ítem',
        error_messages={
            'required': 'Seleccione el ítem con el que se confirma el punto.',
            'invalid_choice': 'Seleccione un ítem activo del cargo y la delegación '
                              'del Funcionario asignado.',
        })

    def __init__(self, *args, inscripcion, **kwargs):
        super().__init__(*args, **kwargs)
        self.inscripcion = inscripcion
        self.fields['item'].queryset = items_confirmables(inscripcion)
