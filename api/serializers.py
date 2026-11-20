"""Serializadores: deciden qué campos salen en el JSON y validan lo que llega."""
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from actividades.models import Actividad, Evidencia
from actividades.solicitudes import Solicitud
from cuentas.models import Usuario
from cuentas.validadores import Rol
from indicadores.models import Item, MetaItem, Periodo
from organizacion.models import (
    Cargo, CategoriaOrganizacion, Delegacion, FelicitacionReclamo,
    OrganizacionComunitaria, Persona, ReglaAlerta,
)


def usuario_de(serializer):
    """El usuario que hizo la petición (viene del token)."""
    return serializer.context['request'].user


# ---------------------------------------------------------------------------
# Base para guardar con las mismas reglas de la web.
# Los modelos tienen sus reglas en clean() (por ejemplo, que dos períodos no se
# solapen). DRF no las ejecuta solo, así que aquí se llama a full_clean() antes
# de guardar. Si una regla falla, la API responde 400 con el mensaje del modelo.
# ---------------------------------------------------------------------------
class SerializerConReglas(serializers.ModelSerializer):

    def create(self, datos):
        objeto = self.Meta.model(**datos)
        objeto.full_clean()
        objeto.save()
        return objeto

    def update(self, objeto, datos):
        for campo, valor in datos.items():
            setattr(objeto, campo, valor)
        objeto.full_clean()
        objeto.save()
        return objeto


# ---------------------------------------------------------------------------
# Datos sensibles.
# Si quien consulta no tiene permiso, estos campos se sacan del JSON.
# Por defecto solo el Administrador los ve.
# ---------------------------------------------------------------------------
class OcultaSensibles:
    campos_sensibles = []

    def puede_ver_sensibles(self, objeto):
        return usuario_de(self).rol == Rol.ADMINISTRADOR

    def to_representation(self, objeto):
        datos = super().to_representation(objeto)
        if not self.puede_ver_sensibles(objeto):
            for campo in self.campos_sensibles:
                datos.pop(campo, None)
        return datos


# =============================== Organización ===============================

class DelegacionSerializer(serializers.ModelSerializer):
    class Meta:
        model= Delegacion
        fields = ["id","nombre","activa"]
        read_only_fields = ['id']


class CargoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cargo
        fields = ['id', 'nombre', 'descripcion', 'activo']
        read_only_fields = ['id']


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoriaOrganizacion
        fields = ['id', 'nombre', 'descripcion', 'activa']
        read_only_fields = ['id']


class OrganizacionSerializer(SerializerConReglas):
    delegacion_nombre = serializers.CharField(source='delegacion.nombre', read_only=True)
    categoria_nombre = serializers.CharField(source='categoria.nombre', read_only=True, default=None)

    class Meta:
        model = OrganizacionComunitaria
        fields = ['id', 'nombre', 'delegacion', 'delegacion_nombre', 'categoria', 'categoria_nombre',
                  'activa', 'domicilio_legal', 'socios_activos', 'socios_detalle',
                  'fecha_constitucion', 'numero_registro_pj', 'fecha_inscripcion', 'registro_directorio']
        read_only_fields = ['id']


class PersonaPublicaSerializer(serializers.ModelSerializer):
    """Lo que ve un perfil que no es Administrador: solo el nombre."""

    class Meta:
        model = Persona
        fields = ['id', 'nombre']
        read_only_fields = ['id', 'nombre']


class PersonaSerializer(serializers.ModelSerializer):
    """Lo que ve el Administrador: con RUT, teléfono y correo."""

    rut_formateado = serializers.CharField(read_only=True)

    class Meta:
        model = Persona
        fields = ['id', 'rut', 'rut_formateado', 'nombre', 'telefono', 'email', 'preservada']
        read_only_fields = ['id', 'preservada']

    # Persona guarda una auditoría de quién la cambió, por eso se le pasa el actor.
    def create(self, datos):
        persona = Persona(**datos)
        persona.save(actor=usuario_de(self))
        return persona

    def update(self, persona, datos):
        for campo, valor in datos.items():
            setattr(persona, campo, valor)
        persona.save(actor=usuario_de(self))
        return persona


class FelicitacionReclamoSerializer(OcultaSensibles, SerializerConReglas):
    # La procedencia dice quién felicitó o reclamó: no la ve el Funcionario ni el Coordinador.
    campos_sensibles = ['procedencia']
    delegacion_nombre = serializers.CharField(source='delegacion.nombre', read_only=True)
    creado_por_nombre = serializers.CharField(source='creado_por.get_full_name', read_only=True)

    class Meta:
        model = FelicitacionReclamo
        fields = ['id', 'tipo', 'fecha', 'asunto', 'descripcion', 'procedencia',
                  'delegacion', 'delegacion_nombre', 'creado_por_nombre', 'creado_en']
        read_only_fields = ['id', 'delegacion', 'creado_en']

    def puede_ver_sensibles(self, objeto):
        return usuario_de(self).rol in (Rol.ADMINISTRADOR, Rol.DELEGADO)


class ReglaAlertaSerializer(SerializerConReglas):
    class Meta:
        model = ReglaAlerta
        fields = ['id', 'nombre', 'tipo', 'dias_anticipacion', 'prioridad', 'activa',
                  'actualizado_por', 'actualizado_en']
        read_only_fields = ['id', 'actualizado_por', 'actualizado_en']


# =============================== Indicadores ================================

class PeriodoSerializer(SerializerConReglas):
    class Meta:
        model = Periodo
        fields = ['id', 'nombre', 'fecha_inicio', 'fecha_fin', 'abierto']
        read_only_fields = ['id']


class ItemSerializer(SerializerConReglas):
    cargo_nombre = serializers.CharField(source='cargo.nombre', read_only=True)
    delegacion_nombre = serializers.CharField(source='delegacion.nombre', read_only=True)

    class Meta:
        model = Item
        fields = ['id', 'nombre', 'cargo', 'cargo_nombre', 'delegacion', 'delegacion_nombre', 'activo']
        read_only_fields = ['id']


class MetaSerializer(SerializerConReglas):
    item_nombre = serializers.CharField(source='item.nombre', read_only=True)
    periodo_nombre = serializers.CharField(source='periodo.nombre', read_only=True)

    class Meta:
        model = MetaItem
        fields = ['id', 'item', 'item_nombre', 'periodo', 'periodo_nombre', 'objetivo', 'peso']
        read_only_fields = ['id']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Un Delegado solo puede poner metas a los ítems de su delegación.
        request = self.context.get('request')
        if request and request.user.is_authenticated and request.user.rol == Rol.DELEGADO:
            self.fields['item'].queryset = Item.objects.filter(delegacion_id=request.user.delegacion_id)


# ================================= Cuentas ==================================

class UsuarioPublicoSerializer(serializers.ModelSerializer):
    """Lo que ve un perfil que no es Administrador: sin correo ni datos de acceso."""

    nombre = serializers.CharField(source='get_full_name', read_only=True)
    delegacion_nombre = serializers.CharField(source='delegacion.nombre', read_only=True, default=None)
    cargo_nombre = serializers.CharField(source='cargo.nombre', read_only=True, default=None)

    class Meta:
        model = Usuario
        fields = ['id', 'nombre', 'rol', 'delegacion', 'delegacion_nombre', 'cargo', 'cargo_nombre', 'is_active']
        read_only_fields = fields


class UsuarioSerializer(serializers.ModelSerializer):
    """Lo que ve el Administrador. La contraseña se recibe, pero nunca se devuelve."""

    password = serializers.CharField(write_only=True, required=False, style={'input_type': 'password'},
                                     help_text='Obligatoria al crear. Se guarda cifrada y nunca se muestra.')
    delegacion_nombre = serializers.CharField(source='delegacion.nombre', read_only=True, default=None)
    cargo_nombre = serializers.CharField(source='cargo.nombre', read_only=True, default=None)

    class Meta:
        model = Usuario
        fields = ['id', 'email', 'first_name', 'last_name', 'rol', 'delegacion', 'delegacion_nombre',
                  'cargo', 'cargo_nombre', 'is_active', 'last_login', 'date_joined', 'password']
        read_only_fields = ['id', 'is_active', 'last_login', 'date_joined']

    def validate(self, datos):
        clave = datos.get('password')
        if self.instance is None and not clave:
            raise serializers.ValidationError({'password': 'La contraseña es obligatoria al crear.'})
        if clave:
            # Mismas reglas de contraseña que la web (largo mínimo, no muy común, etc.).
            usuario = self.instance or Usuario(**{k: v for k, v in datos.items() if k != 'password'})
            validate_password(clave, usuario)
        return datos

    def create(self, datos):
        clave = datos.pop('password')
        usuario = Usuario(**datos)
        usuario.set_password(clave)
        usuario.save()
        return usuario

    def update(self, usuario, datos):
        clave = datos.pop('password', None)
        for campo, valor in datos.items():
            setattr(usuario, campo, valor)
        if clave:
            usuario.set_password(clave)
        usuario.save()
        return usuario


# =============================== Actividades ================================

class ActividadSerializer(OcultaSensibles, serializers.ModelSerializer):
    # El contacto y el teléfono son del vecino atendido: solo los ve el
    # Administrador y el funcionario dueño de la actividad.
    campos_sensibles = ['contacto', 'telefono']

    funcionario_nombre = serializers.CharField(source='funcionario.get_full_name', read_only=True)
    item_nombre = serializers.CharField(source='item.nombre', read_only=True)
    tiene_contacto = serializers.SerializerMethodField()
    estado_evidencia = serializers.SerializerMethodField()
    observacion_evidencia = serializers.SerializerMethodField()

    class Meta:
        model = Actividad
        fields = ['id', 'codigo', 'funcionario', 'funcionario_nombre', 'item', 'item_nombre',
                  'fecha', 'descripcion', 'accion', 'contacto', 'telefono', 'tiene_contacto',
                  'ingresa_agenda', 'tipo_declarado', 'beneficiario_declarado',
                  'estado_evidencia', 'observacion_evidencia', 'asignada_por', 'creada_en']
        read_only_fields = ['id', 'codigo', 'asignada_por', 'creada_en']
        extra_kwargs = {
            'funcionario': {'required': False,
                            'help_text': 'Solo lo manda el Delegado al asignar. '
                                         'El Funcionario siempre registra a su nombre.'},
        }

    def puede_ver_sensibles(self, actividad):
        usuario = usuario_de(self)
        return usuario.rol == Rol.ADMINISTRADOR or actividad.funcionario_id == usuario.pk

    # Para quien no ve el teléfono: igual sabe si la actividad tiene contacto completo.
    def get_tiene_contacto(self, actividad) -> bool:
        return bool(actividad.contacto.strip() and actividad.telefono.strip())

    def get_estado_evidencia(self, actividad) -> str:
        evidencia = Evidencia.objects.filter(actividad=actividad).first()
        return evidencia.estado if evidencia else 'sin_evidencia'

    def get_observacion_evidencia(self, actividad) -> str:
        evidencia = Evidencia.objects.filter(actividad=actividad).first()
        return evidencia.observacion if evidencia else ''


class ActividadEdicionSerializer(ActividadSerializer):
    """Al editar no se cambia el dueño, el ítem ni la fecha; solo el detalle."""

    class Meta(ActividadSerializer.Meta):
        read_only_fields = ['id', 'codigo', 'asignada_por', 'creada_en', 'funcionario', 'item', 'fecha']


class EvidenciaSerializer(serializers.Serializer):
    archivo = serializers.ImageField(help_text='Foto JPG, PNG o WEBP de hasta 5 MB.')
    tipo_declarado = serializers.ChoiceField(choices=['ejecucion', 'preparacion'], required=False)
    beneficiario_declarado = serializers.ChoiceField(choices=['otro', 'delegado'], required=False)


class ValidacionSerializer(serializers.Serializer):
    accion = serializers.ChoiceField(choices=['aprobar', 'rechazar'])
    observacion = serializers.CharField(required=False, allow_blank=True, default='',
                                        help_text='Obligatoria al rechazar.')
    revision = serializers.IntegerField(required=False, allow_null=True, default=None,
                                        help_text='Solo si la actividad tiene una corrección enviada.')

    def validate(self, datos):
        if datos['accion'] == 'rechazar' and not datos['observacion'].strip():
            raise serializers.ValidationError({'observacion': 'El rechazo exige un motivo.'})
        return datos


class SolicitudSerializer(OcultaSensibles, serializers.ModelSerializer):
    """Solicitudes futuras del Tubo. En la API son de solo lectura."""

    campos_sensibles = ['contacto', 'telefono']
    codigo = serializers.CharField(read_only=True)
    funcionario_nombre = serializers.CharField(source='funcionario.get_full_name', read_only=True)
    item_nombre = serializers.CharField(source='item.nombre', read_only=True)

    class Meta:
        model = Solicitud
        fields = ['id', 'codigo', 'funcionario', 'funcionario_nombre', 'item', 'item_nombre', 'descripcion',
                  'contacto', 'telefono', 'junta_vecinos', 'territorio', 'origen', 'area_persona',
                  'fecha_limite', 'dependencia', 'estado', 'actividad', 'creada_en']
        read_only_fields = fields

    def puede_ver_sensibles(self, solicitud):
        usuario = usuario_de(self)
        return usuario.rol == Rol.ADMINISTRADOR or solicitud.funcionario_id == usuario.pk
