"""Endpoints de la API REST del SGR.

Cada ViewSet dice:
  - de dónde saca los datos (queryset / get_queryset),
  - con qué serializador los convierte a JSON,
  - qué perfil puede leer y cuál puede escribir (capacidad_lectura / capacidad_escritura).

Los permisos usan las mismas capacidades que la web (cuentas/grupos.py),
así la API y la web dejan hacer exactamente lo mismo a cada rol.
"""
from django.core.exceptions import PermissionDenied
from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from actividades.calendario import hoy_local, validar_carga_original
from actividades.cupos import admitir
from actividades.models import Actividad, Evidencia
from actividades.servicios import asignar_actividad, entregar_evidencia
from actividades.solicitudes import Solicitud
from cuentas.models import Usuario
from cuentas.validadores import Rol
from indicadores.models import Item, MetaItem, Periodo
from organizacion import felicitaciones_reclamos
from organizacion.models import (
    Cargo, CategoriaOrganizacion, Delegacion, FelicitacionReclamo, OrganizacionComunitaria, Persona,
    ReglaAlerta,
)

from .excepciones import Conflicto
from .serializers import (
    ActividadEdicionSerializer, ActividadSerializer, CargoSerializer, CategoriaSerializer,
    DelegacionSerializer, EvidenciaSerializer, FelicitacionReclamoSerializer, ItemSerializer,
    MetaSerializer, OrganizacionSerializer, PeriodoSerializer, PersonaPublicaSerializer,
    PersonaSerializer, ReglaAlertaSerializer, SolicitudSerializer, UsuarioPublicoSerializer,
    UsuarioSerializer, ValidacionSerializer,
)


def rol_de(usuario):
    """Rol de quien consulta. Al armar la documentación de Swagger no hay usuario real,
    por eso se usa getattr y devuelve None en ese caso."""
    return getattr(usuario, 'rol', None)


def es_de_delegacion(usuario):
    """Delegado y Funcionario trabajan solo con los datos de su delegación."""
    return rol_de(usuario) in (Rol.DELEGADO, Rol.FUNCIONARIO)


class DesactivarEnVezDeBorrar:
    """DELETE no borra la fila: la desactiva, igual que el botón «Desactivar» de la web.
    Así no se pierde el historial ni se rompen los registros que la usan."""

    campo_activo = 'activa'

    def perform_destroy(self, objeto):
        setattr(objeto, self.campo_activo, False)
        objeto.save(update_fields=[self.campo_activo])


# ============================== Organización ================================

@extend_schema(tags=['Delegaciones'])
class DelegacionViewSet(DesactivarEnVezDeBorrar, viewsets.ModelViewSet):
    """Delegaciones municipales. Escriben Administrador y Coordinador.
    Delegado y Funcionario solo ven la suya. DELETE la desactiva."""

    queryset= Delegacion.objects.order_by('id')
    serializer_class= DelegacionSerializer
    capacidad_escritura = 'delegaciones'
    search_fields = ['nombre']

    def get_queryset(self):
        usuario = self.request.user
        if es_de_delegacion(usuario):
            return self.queryset.filter(pk=usuario.delegacion_id)
        return self.queryset


@extend_schema(tags=['Cargos'])
class CargoViewSet(DesactivarEnVezDeBorrar, viewsets.ModelViewSet):
    """Cargos de los funcionarios. Solo el Administrador escribe. DELETE lo desactiva."""

    queryset = Cargo.objects.order_by('nombre', 'id')
    serializer_class = CargoSerializer
    capacidad_escritura = 'cargos'
    campo_activo = 'activo'
    search_fields = ['nombre']


@extend_schema(tags=['Organizaciones comunitarias'])
class CategoriaViewSet(DesactivarEnVezDeBorrar, viewsets.ModelViewSet):
    """Categorías de organizaciones (junta de vecinos, club, etc.).
    Solo el Administrador escribe. DELETE la desactiva."""

    queryset = CategoriaOrganizacion.objects.order_by('nombre', 'id')
    serializer_class = CategoriaSerializer
    capacidad_escritura = 'comunitarias'
    roles_escritura = [Rol.ADMINISTRADOR]


@extend_schema(tags=['Organizaciones comunitarias'])
class OrganizacionViewSet(DesactivarEnVezDeBorrar, viewsets.ModelViewSet):
    """Organizaciones comunitarias. Todos los perfiles las gestionan, pero Delegado y
    Funcionario solo las de su delegación. DELETE la desactiva."""

    queryset = OrganizacionComunitaria.objects.select_related('delegacion', 'categoria').order_by('nombre', 'id')
    serializer_class = OrganizacionSerializer
    capacidad_lectura = 'comunitarias'
    capacidad_escritura = 'comunitarias'
    search_fields = ['nombre']

    def get_queryset(self):
        usuario = self.request.user
        if es_de_delegacion(usuario):
            return self.queryset.filter(delegacion_id=usuario.delegacion_id)
        return self.queryset

    # Delegado y Funcionario no pueden crear ni mover organizaciones a otra delegación.
    def perform_create(self, serializer):
        usuario = self.request.user
        if es_de_delegacion(usuario):
            serializer.save(delegacion_id=usuario.delegacion_id)
        else:
            serializer.save()

    def perform_update(self, serializer):
        self.perform_create(serializer)


@extend_schema(tags=['Personas'])
class PersonaViewSet(viewsets.ModelViewSet):
    """Personas de las directivas. RUT, teléfono y correo son datos sensibles:
    solo el Administrador los ve y los modifica. El resto ve únicamente el nombre."""

    queryset = Persona.objects.order_by('nombre', 'id')
    capacidad_lectura = 'comunitarias'
    capacidad_escritura = 'comunitarias'
    roles_escritura = [Rol.ADMINISTRADOR]
    search_fields = ['nombre']

    # Dos serializadores distintos según el perfil (estrategia de datos sensibles).
    # (None = generando la documentación: Swagger muestra la vista completa).
    def get_serializer_class(self):
        if rol_de(self.request.user) in (Rol.ADMINISTRADOR, None):
            return PersonaSerializer
        return PersonaPublicaSerializer


@extend_schema(tags=['Felicitaciones y reclamos'])
class FelicitacionReclamoViewSet(viewsets.ModelViewSet):
    """Felicitaciones y reclamos. Solo el Delegado registra, siempre en su delegación.
    No se editan ni se borran: son un registro formal."""

    serializer_class = FelicitacionReclamoSerializer
    capacidad_lectura = 'felicitaciones_lectura'
    capacidad_escritura = 'felicitaciones_creacion'
    roles_escritura = [Rol.DELEGADO]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        if rol_de(self.request.user) is None:  # solo al generar la documentación
            return FelicitacionReclamo.objects.none()
        return felicitaciones_reclamos.registros_visibles(self.request.user).order_by('-fecha', '-id')

    # Se usa el mismo servicio que la web: fija la delegación y quién lo creó.
    def perform_create(self, serializer):
        serializer.instance = felicitaciones_reclamos.crear(self.request.user, dict(serializer.validated_data))


@extend_schema(tags=['Reglas de alerta'])
class ReglaAlertaViewSet(DesactivarEnVezDeBorrar, viewsets.ModelViewSet):
    """Reglas de alerta por plazo de las solicitudes. Solo el Administrador.
    DELETE la desactiva."""

    queryset = ReglaAlerta.objects.order_by('id')
    serializer_class = ReglaAlertaSerializer
    capacidad_lectura = 'alertas'
    capacidad_escritura = 'alertas'

    def perform_create(self, serializer):
        serializer.save(actualizado_por=self.request.user)

    def perform_update(self, serializer):
        serializer.save(actualizado_por=self.request.user)


# =============================== Indicadores ================================

@extend_schema(tags=['Períodos'])
class PeriodoViewSet(viewsets.ModelViewSet):
    """Períodos de evaluación. Solo el Administrador escribe. No se pueden solapar y
    solo uno puede estar abierto. DELETE solo funciona si el período no tiene metas."""

    queryset = Periodo.objects.order_by('-fecha_inicio', 'id')
    serializer_class = PeriodoSerializer
    capacidad_escritura = 'periodos'
    search_fields = ['nombre']


@extend_schema(tags=['Ítems'])
class ItemViewSet(DesactivarEnVezDeBorrar, viewsets.ModelViewSet):
    """Ítems que mide cada cargo en cada delegación. Escriben Administrador y Delegado
    (este último solo en su delegación). DELETE lo desactiva."""

    queryset = Item.objects.select_related('cargo', 'delegacion').order_by('delegacion', 'nombre', 'id')
    serializer_class = ItemSerializer
    capacidad_escritura = 'indicadores'
    campo_activo = 'activo'
    search_fields = ['nombre']

    def get_queryset(self):
        usuario = self.request.user
        if rol_de(usuario) == Rol.FUNCIONARIO:
            return self.queryset.filter(delegacion_id=usuario.delegacion_id, cargo_id=usuario.cargo_id)
        if rol_de(usuario) == Rol.DELEGADO:
            return self.queryset.filter(delegacion_id=usuario.delegacion_id)
        return self.queryset

    # El Delegado siempre crea los ítems en su propia delegación.
    def perform_create(self, serializer):
        usuario = self.request.user
        if rol_de(usuario) == Rol.DELEGADO:
            serializer.save(delegacion_id=usuario.delegacion_id)
        else:
            serializer.save()

    def perform_update(self, serializer):
        self.perform_create(serializer)


@extend_schema(tags=['Metas'])
class MetaViewSet(viewsets.ModelViewSet):
    """Metas de cada ítem en un período (objetivo y peso). Escriben Administrador y
    Delegado. Los pesos de un cargo no pueden pasar de 100 en el período."""

    queryset = MetaItem.objects.select_related('item', 'periodo').order_by('-periodo__fecha_inicio', 'item', 'id')
    serializer_class = MetaSerializer
    capacidad_escritura = 'indicadores'

    def get_queryset(self):
        usuario = self.request.user
        if rol_de(usuario) == Rol.FUNCIONARIO:
            return self.queryset.filter(item__delegacion_id=usuario.delegacion_id, item__cargo_id=usuario.cargo_id)
        if rol_de(usuario) == Rol.DELEGADO:
            return self.queryset.filter(item__delegacion_id=usuario.delegacion_id)
        return self.queryset


# ================================= Cuentas ==================================

@extend_schema(tags=['Usuarios'])
class UsuarioViewSet(DesactivarEnVezDeBorrar, viewsets.ModelViewSet):
    """Cuentas del sistema. Solo el Administrador las crea y edita, y es el único que
    ve el correo y los datos de acceso. DELETE desactiva la cuenta (no puede entrar más)."""

    queryset = Usuario.objects.select_related('delegacion', 'cargo').order_by('last_name', 'first_name', 'id')
    capacidad_escritura = 'usuarios'
    campo_activo = 'is_active'
    search_fields = ['first_name', 'last_name']

    def get_queryset(self):
        usuario = self.request.user
        if rol_de(usuario) == Rol.ADMINISTRADOR:
            return self.queryset
        if rol_de(usuario) == Rol.COORDINADOR:
            return self.queryset.filter(rol=Rol.DELEGADO)
        if rol_de(usuario) == Rol.DELEGADO:
            return self.queryset.filter(rol=Rol.FUNCIONARIO, delegacion_id=usuario.delegacion_id)
        return self.queryset.filter(pk=usuario.pk)

    def get_serializer_class(self):
        if rol_de(self.request.user) in (Rol.ADMINISTRADOR, None):
            return UsuarioSerializer
        return UsuarioPublicoSerializer

    def perform_destroy(self, usuario):
        if usuario.pk == self.request.user.pk:
            raise Conflicto('No puede desactivar su propia cuenta.')
        super().perform_destroy(usuario)


@extend_schema(tags=['Autenticación'], responses=UsuarioSerializer)
class YoView(APIView):
    """Datos de la cuenta dueña del token. Sirve para saber con qué perfil se está consultando."""

    def get(self, request):
        return Response(UsuarioSerializer(request.user, context={'request': request}).data)


# =============================== Actividades ================================

@extend_schema(tags=['Actividades'])
class ActividadViewSet(viewsets.ModelViewSet):
    """Transacción principal: el registro de actividades de los funcionarios.

    Recorrido completo:
      1. POST /actividades/                  el Funcionario registra (o el Delegado asigna)
      2. POST /actividades/{id}/evidencia/   el Funcionario sube la foto
      3. POST /actividades/{id}/validar/     el Delegado aprueba o rechaza

    Se respetan las mismas reglas de la web: 7 registros por día, cierre semanal,
    período abierto e ítem del cargo y delegación del funcionario.
    """

    capacidad_escritura = 'actividades'
    search_fields = ['codigo', 'descripcion']

    def get_queryset(self):
        usuario = self.request.user
        actividades = Actividad.objects.select_related('funcionario', 'item').order_by('-fecha', '-id')
        if rol_de(usuario) == Rol.FUNCIONARIO:
            return actividades.filter(funcionario=usuario)
        if rol_de(usuario) == Rol.DELEGADO:
            return actividades.filter(funcionario__delegacion_id=usuario.delegacion_id)
        return actividades

    def get_serializer_class(self):
        if self.action in ('update', 'partial_update'):
            return ActividadEdicionSerializer
        return ActividadSerializer

    def perform_create(self, serializer):
        usuario = self.request.user
        datos = dict(serializer.validated_data)

        # El Delegado asigna una actividad a un funcionario de su delegación.
        if rol_de(usuario) == Rol.DELEGADO:
            if not datos.get('funcionario'):
                raise ValidationError({'funcionario': 'Indique el funcionario al que asigna la actividad.'})
            serializer.instance = asignar_actividad(usuario, Actividad(**datos))
            return

        # El Funcionario registra a su nombre: el dueño sale del token, no del JSON.
        datos.pop('funcionario', None)
        if datos['fecha'] > hoy_local():
            raise ValidationError({'fecha': 'Una fecha futura es una solicitud del Tubo; regístrela desde la web.'})
        validar_carga_original(datos['fecha'])
        with admitir(usuario.pk):  # cupo de 7 registros por día
            actividad = Actividad(funcionario=usuario, **datos)
            actividad.save()
        serializer.instance = actividad

    def perform_update(self, serializer):
        actividad = serializer.instance
        usuario = self.request.user
        if actividad.funcionario_id != usuario.pk:
            raise PermissionDenied('Solo el funcionario dueño puede editar la actividad.')
        if not actividad.puede_editar(usuario) or actividad.correccion_activa:
            raise Conflicto('La actividad tiene una evidencia en revisión o aprobada y ya no se edita.')
        for campo, valor in serializer.validated_data.items():
            setattr(actividad, campo, valor)
        actividad._actor_cambio = usuario  # para el historial de cambios
        actividad.save()

    def perform_destroy(self, actividad):
        # El historial de una actividad es de solo agregar (no se borra), por eso
        # una actividad registrada no se elimina. Se informa con un 409 claro.
        raise Conflicto('Las actividades no se eliminan para conservar su historial de cambios. '
                        'Si fue un error, edítela mientras no tenga evidencia aprobada.')

    @extend_schema(request={'multipart/form-data': EvidenciaSerializer}, responses={201: ActividadSerializer})
    @action(detail=True, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def evidencia(self, request, pk=None):
        """Paso 2: el funcionario dueño sube la foto de evidencia (queda pendiente de revisión)."""
        actividad = self.get_object()
        entrada = EvidenciaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data
        entregar_evidencia(request.user, actividad, datos['archivo'],
                           tipo_declarado=datos.get('tipo_declarado'),
                           beneficiario_declarado=datos.get('beneficiario_declarado'))
        actividad.refresh_from_db()
        return Response(ActividadSerializer(actividad, context={'request': request}).data,
                        status=status.HTTP_201_CREATED)

    @extend_schema(request=ValidacionSerializer, responses=ActividadSerializer)
    @action(detail=True, methods=['post'])
    def validar(self, request, pk=None):
        """Paso 3: el Delegado de la delegación aprueba o rechaza la evidencia."""
        actividad = self.get_object()
        entrada = ValidacionSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data
        evidencia = Evidencia.objects.filter(actividad=actividad).first()
        if evidencia is None:
            raise Conflicto('La actividad todavía no tiene evidencia para revisar.')
        with transaction.atomic():
            if datos['accion'] == 'aprobar':
                evidencia.aprobar(request.user, revision=datos['revision'])
            else:
                evidencia.rechazar(request.user, datos['observacion'], revision=datos['revision'])
        actividad.refresh_from_db()
        return Response(ActividadSerializer(actividad, context={'request': request}).data)


@extend_schema(tags=['Actividades'])
class SolicitudViewSet(viewsets.ReadOnlyModelViewSet):
    """Solicitudes futuras del Tubo (solo lectura). Mismo alcance que las actividades."""

    serializer_class = SolicitudSerializer
    search_fields = ['descripcion']

    def get_queryset(self):
        usuario = self.request.user
        solicitudes = Solicitud.objects.select_related('funcionario', 'item').order_by('fecha_limite', 'id')
        if rol_de(usuario) == Rol.FUNCIONARIO:
            return solicitudes.filter(funcionario=usuario)
        if rol_de(usuario) == Rol.DELEGADO:
            return solicitudes.filter(funcionario__delegacion_id=usuario.delegacion_id)
        return solicitudes
