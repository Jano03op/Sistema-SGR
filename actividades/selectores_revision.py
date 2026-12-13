"""Bandeja paginable de revisión; no modifica los resúmenes del inicio."""
from django.db.models import Case, CharField, DateTimeField, Exists, F, OuterRef, Q, Subquery, Value, When
from django.db.models.functions import Coalesce, Greatest

from indicadores.models import Periodo
from .models import Actividad, CambioActividad, CorreccionActividad, Evidencia, Validacion, VersionCorreccion
from .solicitudes import Solicitud

from .validadores import ATENCION_NO_DELEGADA, CONTACTO_NO_VACIO, EJECUCION


def compromisos_del_tubo() -> 'Exists':
    """Anota ``es_compromiso``: la actividad nació de una solicitud del Tubo."""
    from django.db.models import Exists, OuterRef

    return Exists(Solicitud.objects.filter(actividad_id=OuterRef('pk')))


def revision_historica_pendiente() -> Q:
    """Detecta positivos ordinarios incompletos sin una exclusión ya conocida."""
    return (
        Q(evidencia__estado=Evidencia.Estado.APROBADA, puntuar=True,
          contacto__regex=CONTACTO_NO_VACIO, telefono__regex=CONTACTO_NO_VACIO)
        & ~Q(origen=Actividad.Origen.BENEFICIO)
        & Q(tipo_confirmado__in=('', EJECUCION))
        & Q(beneficiario_confirmado__in=('', ATENCION_NO_DELEGADA))
        & (Q(tipo_confirmado='') | Q(beneficiario_confirmado=''))
    )


def decision_puntaje_pendiente() -> Q:
    """Incluye las decisiones nuevas y las históricas que requieren confirmación."""
    return (Q(evidencia__estado=Evidencia.Estado.APROBADA, puntuar__isnull=True)
            | revision_historica_pendiente())


ESTADOS_REVISION = (
    ('', 'Todas'),
    ('evidencia', 'Por revisar evidencia'),
    ('puntaje', 'Por decidir puntaje'),
    ('seguimiento', 'En seguimiento'),
    ('cerrado', 'Período cerrado'),
)

# Estados que forman la cola operativa: ``Todas`` nunca incluye revisados ni
# actividades solo en seguimiento o con período cerrado.
ESTADOS_PENDIENTES = ('evidencia', 'puntaje')

VISTAS_REVISION = (
    ('', 'Pendientes'),
    ('revisados', 'Revisados'),
)


def bandeja_revisados(usuario):
    """Actividades ya validadas de la delegación, de la decisión más reciente a la más antigua.

    Una actividad está revisada cuando su evidencia quedó aprobada y el Delegado
    registró la decisión de puntaje; no modifica la cola pendiente ni reabre
    ninguna actividad.
    """
    decisiones = (CambioActividad.objects
                  .filter(actividad_id=OuterRef('pk'), accion=CambioActividad.Accion.PUNTAJE)
                  .order_by('-registrado_en', '-pk'))
    aprobaciones = (Validacion.objects
                    .filter(evidencia__actividad_id=OuterRef('pk'),
                            resultado=Evidencia.Estado.APROBADA)
                    .order_by('-registrada_en', '-pk'))
    correcciones = CorreccionActividad.objects.filter(
        actividad_id=OuterRef('pk'), estado__in=CorreccionActividad.ESTADOS_ACTIVOS)
    return (Actividad.objects
            .filter(funcionario__delegacion_id=usuario.delegacion_id,
                    evidencia__estado=Evidencia.Estado.APROBADA, puntuar__isnull=False)
            .select_related('funcionario', 'item', 'evidencia')
            .annotate(
                es_compromiso=compromisos_del_tubo(),
                fecha_decision=Subquery(decisiones.values('registrado_en')),
                fecha_aprobacion=Subquery(aprobaciones.values('registrada_en')),
                espera_correccion=Exists(correcciones))
            .order_by(F('fecha_decision').desc(nulls_last=True), F('fecha_aprobacion').desc(nulls_last=True), '-pk'))


def bandeja_revision(usuario, estado=''):
    """Una fila por actividad del alcance delegado, sin truncar los resultados.

    El período cerrado y la corrección solicitada tienen precedencia sobre
    evidencia/puntaje: esos casos se consultan, no son decisiones disponibles.
    La autorización de acceso sigue a cargo de la vista de revisión existente.
    """
    correcciones = CorreccionActividad.objects.filter(
        actividad_id=OuterRef('pk'), estado__in=CorreccionActividad.ESTADOS_ACTIVOS)
    periodos = Periodo.objects.filter(
        abierto=True, fecha_inicio__lte=OuterRef('fecha'), fecha_fin__gte=OuterRef('fecha'))
    cambios = CambioActividad.objects.filter(actividad_id=OuterRef('pk'),
        accion=CambioActividad.Accion.EVIDENCIA_CORREGIDA).order_by('-registrado_en', '-pk')
    entregas = CambioActividad.objects.filter(actividad_id=OuterRef('pk'),
        accion=CambioActividad.Accion.EVIDENCIA_ENTREGADA)
    versiones = VersionCorreccion.objects.filter(correccion__actividad_id=OuterRef('pk')).order_by('-creada_en', '-pk')
    rechazos = Validacion.objects.filter(evidencia__actividad_id=OuterRef('pk'),
        resultado=Evidencia.Estado.RECHAZADA).order_by('-registrada_en', '-pk')
    actividades = (Actividad.objects.filter(funcionario__delegacion_id=usuario.delegacion_id)
        .select_related('funcionario', 'item', 'evidencia')
        .annotate(periodo_abierto=Exists(periodos),
                  es_compromiso=compromisos_del_tubo(),
                  tiene_correccion=Exists(correcciones),
                  espera_correccion=Exists(correcciones.filter(estado='solicitada')),
                  correccion_enviada=Exists(correcciones.filter(estado='enviada')))
        .filter(Q(evidencia__estado=Evidencia.Estado.PENDIENTE)
                | decision_puntaje_pendiente()
                | Q(tiene_correccion=True)
                | Q(asignada_por__isnull=False, evidencia__isnull=True))
        .annotate(estado_revision=Case(
            When(periodo_abierto=False, then=Value('cerrado')),
            When(espera_correccion=True, then=Value('seguimiento')),
            When(evidencia__estado=Evidencia.Estado.PENDIENTE, then=Value('evidencia')),
            When(decision_puntaje_pendiente() & Q(correccion_enviada=False), then=Value('puntaje')),
            default=Value('seguimiento'), output_field=CharField()))
        .annotate(_entrega=Exists(entregas),
                  _cambio=Subquery(cambios.values('registrado_en')[:1]),
                  _version=Subquery(versiones.values('creada_en')[:1]),
                  _rechazo=Subquery(rechazos.values('registrada_en')[:1]))
        .annotate(_reenvio=Greatest(Coalesce('_cambio', '_version'), Coalesce('_version', '_cambio')))
        .annotate(pendiente_desde=Case(
            When(evidencia__estado=Evidencia.Estado.APROBADA, then=F('evidencia__validada_en')),
            When(_rechazo__isnull=False, _reenvio__gt=F('_rechazo'), then=F('_reenvio')),
            When(_rechazo__isnull=False, then=Value(None)),
            When(_reenvio__isnull=False, then=F('_reenvio')),
            When(_entrega=True, then=F('evidencia__subida_en')),
            default=Value(None), output_field=DateTimeField()))
        .order_by(F('pendiente_desde').asc(nulls_last=True), 'pk'))
    if estado:
        actividades = actividades.filter(estado_revision=estado)
    return actividades
