"""Alta de una inscripción de beneficio (S1-S3, S5, S10) y el formulario de la
asignación de cierre (T1: S1, S2).

El formulario no escribe un RUT en la inscripción: lo usa para resolver el
menor en el maestro compartido ``Persona`` y, si no existe, lo crea con su
nombre (S10, RN-24). La delegación del Delegado se fija desde su cuenta y no
puede cambiarse desde el POST (RN-17).

El correo de quien registra no se escribe: es un dato de la cuenta que inscribe
y se toma del actor en el servidor (S4). El formulario no ofrece ese campo y un
correo enviado en el POST se ignora, así el registro siempre queda con el correo
de la cuenta que hizo el alta, sea Administración, Coordinación, Delegación o el
Funcionario asignado.

El Funcionario con una asignación de cierre abierta inscribe bajo esa
asignación: la festividad y la delegación salen de ella y no se eligen en el
formulario, así que un identificador ajeno o una asignación cerrada no se
encuentran y el alta se rechaza. Administración, Coordinación y Delegación
conservan el alta directa, sin asignación de cierre.
"""

from django import forms
from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.db import IntegrityError, transaction

from cuentas.models import Usuario
from cuentas.validadores import Rol, normalizar_nombre
from indicadores.models import Item
from organizacion.models import (Cargo, Delegacion, OrganizacionComunitaria,
                                 Persona)
from organizacion.validadores import normalizar_rut

from . import cierres, duplicados
from .asignaciones import funcionarios_asignables
from .models import Festividad, Inscripcion, RangoEdad, TramoRSH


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
        # ``correo`` no se elige: se copia de la cuenta que inscribe (S4).
        fields = ('festividad', 'delegacion', 'rango_edad', 'genero', 'folio_rsh',
                  'tramo_rsh', 'agrupacion', 'telefono')
        labels = {
            'folio_rsh': 'Folio de la cartola RSH',
            'agrupacion': 'JJ.VV. o agrupación que solicita',
        }
        help_texts = {
            'festividad': 'Solo se inscribe dentro de su ventana y con la festividad activa.',
            'agrupacion': 'Debe pertenecer a la misma delegación de la inscripción.',
            'telefono': 'Nueve dígitos, comenzando con 9.',
        }

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        self.actor = actor
        # El modelo compara la asignación de cierre con quien registra antes de
        # guardar: la cuenta se deja puesta en la instancia desde el inicio.
        self.instance.creado_por = actor
        # El correo es un dato de la cuenta, no del formulario: se resuelve aquí
        # y se vuelve a fijar al guardar, sin leer el POST (S4).
        self.instance.correo = actor.email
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
        if actor.rol in (Rol.DELEGADO, Rol.FUNCIONARIO):
            # La delegación responsable no se elige: es la de la cuenta que inscribe.
            self.fields.pop('delegacion')
            self.instance.delegacion = actor.delegacion
        if actor.rol == Rol.FUNCIONARIO:
            # El asignado inscribe bajo su propia asignación de cierre abierta.
            self.fields.pop('festividad')
            abiertas = list(cierres.asignaciones_abiertas(actor))
            self.fields['cierre'] = forms.ModelChoiceField(
                queryset=cierres.asignaciones_abiertas(actor),
                label='Asignación de cierre',
                empty_label=None if len(abiertas) == 1 else 'Seleccione una asignación',
                error_messages={
                    'required': 'Seleccione su asignación de cierre abierta.',
                    'invalid_choice': 'Seleccione una de sus asignaciones de '
                                      'cierre abiertas.',
                })
            if len(abiertas) == 1:
                self.fields['cierre'].initial = abiertas[0].pk
        # El orden sigue los tres bloques de la pantalla (S4): contexto y
        # origen, datos del menor y cartola RSH.
        self.order_fields([campo for campo in (
            'cierre', 'festividad', 'delegacion', 'agrupacion', 'telefono', 'rut',
            'nombre', 'genero', 'rango_edad', 'folio_rsh', 'tramo_rsh')
            if campo in self.fields])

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
        cierre = datos.get('cierre')
        if cierre is not None:
            # La festividad y la delegación se derivan de la asignación elegida;
            # el servicio vuelve a comprobarlo con la asignación bloqueada.
            self.instance.asignacion_cierre = cierre
            self.instance.festividad = cierre.festividad
            self.instance.delegacion = cierre.delegacion
        rut = datos.get('rut')
        festividad = datos.get('festividad')
        if festividad is None and self.instance.festividad_id:
            # El asignado no elige la festividad: se lee de su asignación.
            festividad = self.instance.festividad
        if rut and festividad:
            self.persona_existente = Persona.buscar_por_rut(rut)
            if duplicados.inscripcion_de(festividad, self.persona_existente) is not None:
                self.duplicado_detectado = True
                self.add_error('rut', 'RUT ya ingresado.')
        return datos

    def add_error(self, field, error):
        """Un error del modelo sobre un campo que no se elige se informa general.

        El asignado no elige festividad ni delegación —salen de su asignación de
        cierre—, pero el modelo puede rechazar la festividad (ventana) o la
        delegación. El mensaje se muestra como error del formulario en vez de
        romper el render de un campo que no existe en la pantalla.
        """
        if not isinstance(error, ValidationError):
            error = ValidationError(error)
        if hasattr(error, 'error_dict'):
            remapeado = {}
            for campo, mensajes in error.error_dict.items():
                clave = (campo if campo == NON_FIELD_ERRORS or campo in self.fields
                         else NON_FIELD_ERRORS)
                remapeado.setdefault(clave, []).extend(mensajes)
            error = ValidationError(remapeado)
            field = None
        return super().add_error(field, error)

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
            if actor.rol in (Rol.DELEGADO, Rol.FUNCIONARIO):
                inscripcion.delegacion = actor.delegacion
            if 'cierre' in datos:
                inscripcion.asignacion_cierre = datos['cierre']
            inscripcion.creado_por = actor
            # El correo registrado es siempre el de la cuenta que inscribe: el
            # POST no puede cambiarlo ni aportarlo (S4).
            inscripcion.correo = actor.email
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


class FormularioAsignacionCierre(forms.Form):
    """Asignación de cierre del Delegado: festividad, cargo, Funcionario e ítem (S1).

    El cargo es la plantilla que acota los destinatarios y el Funcionario es una
    persona explícita. Los catálogos se acotan a la delegación del Delegado; la
    relación entre cargo, Funcionario e ítem la valida el modelo una sola vez
    (``AsignacionCierre.clean``), así el POST por URL directa no puede aceptar una
    combinación que la pantalla no ofrece.
    """

    festividad = forms.ModelChoiceField(
        queryset=Festividad.objects.none(), label='Festividad',
        empty_label='Seleccione una festividad',
        error_messages={
            'required': 'Seleccione la festividad del cierre.',
            'invalid_choice': 'Seleccione una festividad activa.',
        })
    cargo = forms.ModelChoiceField(
        queryset=Cargo.objects.none(), label='Cargo (plantilla)',
        empty_label='Seleccione un cargo',
        error_messages={
            'required': 'Seleccione el cargo del cierre.',
            'invalid_choice': 'Seleccione un cargo activo.',
        })
    funcionario = forms.ModelChoiceField(
        queryset=Usuario.objects.none(), label='Funcionario asignado',
        empty_label='Seleccione un funcionario',
        error_messages={
            'required': 'Seleccione el Funcionario que registra a los menores.',
            'invalid_choice': 'Seleccione un Funcionario activo de su delegación.',
        })
    item = forms.ModelChoiceField(
        queryset=Item.objects.none(), label='Ítem del cierre',
        empty_label='Seleccione un ítem',
        error_messages={
            'required': 'Seleccione el ítem con el que se crea la actividad.',
            'invalid_choice': 'Seleccione un ítem activo de su delegación.',
        })

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        self.actor = actor
        self.fields['festividad'].queryset = (
            Festividad.objects.filter(activa=True).order_by('-anio', 'nombre'))
        self.fields['cargo'].queryset = (
            Cargo.objects.filter(activo=True).order_by('nombre', 'pk'))
        # Solo los destinatarios válidos: el POST por URL directa con otra cuenta
        # no encuentra elección y se rechaza, igual que la asignación de fila.
        self.fields['funcionario'].queryset = (
            Usuario.objects.filter(
                is_active=True, rol=Rol.FUNCIONARIO,
                delegacion_id=actor.delegacion_id)
            .order_by('first_name', 'last_name', 'pk'))
        self.fields['item'].queryset = (
            Item.objects.filter(
                activo=True, delegacion_id=actor.delegacion_id)
            .order_by('nombre', 'pk'))
