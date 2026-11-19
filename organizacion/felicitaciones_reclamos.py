"""Autorización, escritura y metas de felicitaciones y reclamos."""
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import Count, Q

from cuentas.grupos import tiene_capacidad
from cuentas.models import Usuario
from cuentas.servicios import _identidad_serializada
from cuentas.validadores import Rol
from agenda.reconocimientos import referencia_meta
from .models import (Delegacion, FelicitacionReclamo, MetaFelicitacionReclamo,
                     validar_archivo_respaldo)

CAMPOS = frozenset(('tipo', 'fecha', 'asunto', 'descripcion', 'procedencia', 'funcionario'))
CAMPOS_META = frozenset(('funcionario', 'anio', 'trimestre', 'meta_felicitaciones', 'maximo_reclamos'))
MESES_TRIMESTRE = {1: (1, 2, 3), 2: (4, 5, 6), 3: (7, 8, 9), 4: (10, 11, 12)}

MENSAJE_FUNCIONARIO = 'El funcionario debe estar activo y pertenecer a su delegación.'
MENSAJE_RESPALDO_OBLIGATORIO = 'Adjunte el respaldo formal en PDF, JPG o PNG.'
MENSAJE_RESPALDO_SOLO_FELICITACION = 'El respaldo formal solo aplica a felicitaciones.'


def actor_vigente(actor, *, escritura=False, bloqueo=False):
    if not actor.is_authenticated or not actor.pk:
        raise PermissionDenied('La cuenta no está autorizada.')
    vigente = Usuario.objects.filter(pk=actor.pk).first()
    capacidad = 'felicitaciones_creacion' if escritura else 'felicitaciones_lectura'
    if not vigente or not tiene_capacidad(vigente, capacidad):
        raise PermissionDenied('El perfil no tiene permiso para esta operación.')
    if escritura and vigente.rol != Rol.DELEGADO:
        raise PermissionDenied('El perfil no tiene permiso para esta operación.')
    if vigente.rol in (Rol.DELEGADO, Rol.FUNCIONARIO):
        delegaciones = Delegacion.objects.select_for_update() if bloqueo else Delegacion.objects
        if not delegaciones.filter(pk=vigente.delegacion_id, activa=True).exists():
            raise PermissionDenied('La delegación no está activa.')
    return vigente


def registros_visibles(actor):
    consulta = FelicitacionReclamo.objects.select_related('delegacion', 'creado_por', 'funcionario')
    if actor.rol in (Rol.DELEGADO, Rol.FUNCIONARIO):
        consulta = consulta.filter(delegacion_id=actor.delegacion_id)
    return consulta


def personas_filtrables(actor):
    """Personas con registros que el actor ya puede ver: selector de solo lectura.

    No amplía permisos ni esconde historia: mientras un registro siga visible, su
    persona aparece aunque ya no esté activa. No crea, no guarda y no puntúa.
    """
    from cuentas.models import Rol, Usuario

    # Personas con registros visibles (incluye historia de quien ya no está activo o se
    # trasladó) más la plantilla de personas que el actor ya puede consultar: un
    # compañero autorizado sin registros también es un resultado válido, nunca un 404.
    con_registros = registros_visibles(actor).exclude(funcionario=None).values('funcionario_id')
    plantilla = Usuario.objects.filter(rol=Rol.FUNCIONARIO)
    if actor.rol in (Rol.DELEGADO, Rol.FUNCIONARIO):
        plantilla = plantilla.filter(delegacion_id=actor.delegacion_id)
    return Usuario.objects.filter(Q(pk__in=con_registros) | Q(pk__in=plantilla)).distinct().order_by('first_name', 'last_name')


def funcionario_asignable(actor, valor):
    """Releer el destinatario: Funcionario activo de la delegación del Delegado."""
    from actividades.selectores import funcionarios_asignables

    identificador = getattr(valor, 'pk', valor)
    funcionario = None
    if identificador not in (None, ''):
        funcionario = funcionarios_asignables(actor).filter(pk=identificador).first()
    if funcionario is None:
        raise ValidationError({'funcionario': MENSAJE_FUNCIONARIO})
    return funcionario


def crear(actor, datos, respaldo=None):
    if set(datos) != CAMPOS:
        raise ValidationError('Se enviaron campos no permitidos.')
    with _identidad_serializada(actor) as vigente:
        vigente = actor_vigente(vigente, escritura=True, bloqueo=True)
        funcionario = funcionario_asignable(vigente, datos['funcionario'])
        if datos['tipo'] == FelicitacionReclamo.Tipo.FELICITACION and respaldo is None:
            raise ValidationError({'respaldo': MENSAJE_RESPALDO_OBLIGATORIO})
        if datos['tipo'] == FelicitacionReclamo.Tipo.RECLAMO and respaldo is not None:
            raise ValidationError({'respaldo': MENSAJE_RESPALDO_SOLO_FELICITACION})
        if respaldo is not None:
            # El contenido se valida antes de escribir cualquier archivo en el almacenamiento.
            validar_archivo_respaldo(respaldo)
        guardado = None
        try:
            with transaction.atomic():
                registro = FelicitacionReclamo(**{**datos, 'funcionario': funcionario},
                                               delegacion_id=vigente.delegacion_id, creado_por=vigente)
                registro.full_clean()
                registro.save()
                if respaldo is not None:
                    nombre = registro._meta.get_field('respaldo').generate_filename(registro, respaldo.name)
                    guardado = default_storage.save(nombre, respaldo)
                    registro.respaldo = guardado
                    registro.save(update_fields=['respaldo'])
                return registro
        except Exception:
            # Ni fila ni archivo sobreviven a un fallo posterior al almacenamiento.
            if guardado:
                default_storage.delete(guardado)
            raise


def metas_visibles(actor):
    consulta = MetaFelicitacionReclamo.objects.select_related('funcionario', 'actualizado_por')
    if actor.rol in (Rol.DELEGADO, Rol.FUNCIONARIO):
        consulta = consulta.filter(funcionario__delegacion_id=actor.delegacion_id)
    return consulta


def meta_trimestral(funcionario, anio, trimestre):
    return MetaFelicitacionReclamo.objects.filter(funcionario=funcionario, anio=anio,
                                                  trimestre=trimestre).first()


def trimestre_calendario(fecha):
    """Trimestre calendario de la fecha del registro (Q4 y Q1 son adyacentes por año)."""
    return (fecha.month - 1) // 3 + 1


def registros_puntuables(periodo=None):
    """Registros asignados que cuentan: reclamos y felicitaciones con respaldo formal.

    Un registro histórico sin funcionario nunca suma a nadie y una felicitación sin
    respaldo formal no cuenta, igual que en el puntaje individual. Con período se acota
    a sus fechas de reporte.
    """
    consulta = FelicitacionReclamo.objects.filter(funcionario__isnull=False).exclude(
        Q(tipo=FelicitacionReclamo.Tipo.FELICITACION) & Q(respaldo=''))
    if periodo is not None:
        consulta = consulta.filter(fecha__gte=periodo.fecha_inicio, fecha__lte=periodo.fecha_fin)
    return consulta


def conteos_trimestre(funcionario, anio, trimestre):
    """Registros del funcionario, acotados a su delegación actual y al trimestre calendario.

    La delegación del registro debe coincidir con la delegación vigente del funcionario:
    un traslado no arrastra los conteos de la delegación anterior.
    """
    if trimestre not in MESES_TRIMESTRE:
        raise ValidationError('El trimestre debe estar entre 1 y 4.')
    conteos = registros_puntuables().filter(
        funcionario=funcionario, delegacion_id=funcionario.delegacion_id,
        fecha__year=anio, fecha__month__in=MESES_TRIMESTRE[trimestre],
    ).aggregate(
        felicitaciones=Count('pk', filter=Q(tipo=FelicitacionReclamo.Tipo.FELICITACION)),
        reclamos=Count('pk', filter=Q(tipo=FelicitacionReclamo.Tipo.RECLAMO)),
    )
    return {'felicitaciones': conteos['felicitaciones'] or 0, 'reclamos': conteos['reclamos'] or 0}


def resumen_trimestral(funcionario, anio, trimestre):
    """Conteos del trimestre y meta vigente; insumo de la integración de puntaje."""
    meta = meta_trimestral(funcionario, anio, trimestre)
    return {**conteos_trimestre(funcionario, anio, trimestre),
            'meta_felicitaciones': meta.meta_felicitaciones if meta else None,
            'maximo_reclamos': meta.maximo_reclamos if meta else None}


def filas_metas(actor):
    """Metas visibles con sus conteos y la comparación de cantidades (no de puntaje)."""
    filas = []
    for meta in metas_visibles(actor):
        resumen = resumen_trimestral(meta.funcionario, meta.anio, meta.trimestre)
        filas.append({
            'meta': meta,
            'resumen': resumen,
            'comparacion': {
                'felicitaciones': referencia_meta(resumen['felicitaciones'],
                                                  meta.meta_felicitaciones),
                'reclamos': referencia_meta(resumen['reclamos'], meta.maximo_reclamos),
            },
        })
    return filas


def fijar_meta(actor, datos):
    """Fijar la meta de referencia de un trimestre; solo el Delegado de la delegación activa."""
    if set(datos) != CAMPOS_META:
        raise ValidationError('Se enviaron campos no permitidos.')
    with _identidad_serializada(actor) as vigente:
        vigente = actor_vigente(vigente, escritura=True, bloqueo=True)
        funcionario = funcionario_asignable(vigente, datos['funcionario'])
        meta = MetaFelicitacionReclamo.objects.select_for_update().filter(
            funcionario=funcionario, anio=datos['anio'], trimestre=datos['trimestre']).first()
        if meta is None:
            meta = MetaFelicitacionReclamo(funcionario=funcionario, anio=datos['anio'],
                                           trimestre=datos['trimestre'])
        meta.meta_felicitaciones = datos['meta_felicitaciones']
        meta.maximo_reclamos = datos['maximo_reclamos']
        meta.actualizado_por = vigente
        meta.save()
        return meta
