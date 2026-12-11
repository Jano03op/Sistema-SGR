"""Agregados de solo lectura de Agenda, sin filtros de equipo o cargo."""
from collections import Counter

from django.db.models import Count, F, OuterRef, Q, Subquery
from django.utils import timezone

from actividades.alertas import cargar_configuracion, condiciones_plazo
from actividades.models import CorreccionActividad, Solicitud
from actividades.selectores_revision import bandeja_revision

from .selectores import compromisos_de, en_periodo


ESTADO = Solicitud.Estado
ABIERTOS = (ESTADO.INGRESADO, ESTADO.PENDIENTE, ESTADO.EN_PROCESO, ESTADO.POR_VERIFICAR)
ETAPAS = (('evidencia', 'Por verificar evidencia'), ('puntaje', 'Por decidir puntaje'),
          ('seguimiento', 'Corrección'))


def panel(columnas, grupos):
    filas = [{'nombre': nombre, 'valores': valores, 'total': sum(valores)}
             for nombre, valores in grupos]
    maximo = max((fila['total'] for fila in filas), default=0)
    for fila in filas:
        fila['resto'] = maximo - fila['total']
    return {'columnas': columnas, 'filas': filas}


def datos_compromisos(delegado, periodo, hoy, vigente):
    base = compromisos_de(delegado).filter(fecha_limite__range=(periodo.fecha_inicio, periodo.fecha_fin))
    base = base.exclude(estado=ESTADO.RETIRADO).order_by()
    abiertos = Q(estado__in=ABIERTOS)
    realizados = Q(estado=ESTADO.REALIZADO)
    comparables = realizados & Q(actividad__fecha__isnull=False, fecha_limite__isnull=False)
    totales = base.aggregate(comparables=Count('pk', filter=comparables), en_plazo=Count(
        'pk', filter=comparables & Q(actividad__fecha__lte=F('fecha_limite'))))
    n, en_plazo = totales['comparables'], totales['en_plazo']
    cierre = f'{en_plazo} de {n} ({round(100 * en_plazo / n)} %)' if n else 'No disponible'

    if vigente:
        config = cargar_configuracion()
        condiciones = condiciones_plazo(config, hoy)
        tramos = [('Vencidos', condiciones['vencida']),
                  (f'Por vencer (0–{config.dias_anticipacion} días)', condiciones['por_vencer']),
                  ('En plazo', condiciones['en_plazo'])]
    else:
        tramos = [('Abiertos registrados', abiertos)]
    conteos = {
        fila['estado']: fila for fila in base.filter(abiertos).values('estado').annotate(**{
            f'tramo{i}': Count('pk', filter=condicion) for i, (_, condicion) in enumerate(tramos)
        })
    }
    plazos = panel([estado.label for estado in ABIERTOS], [
        (nombre, [conteos.get(estado, {}).get(f'tramo{i}', 0) for estado in ABIERTOS])
        for i, (nombre, _) in enumerate(tramos)
    ])
    vencidos = plazos['filas'][0]['total'] if vigente else 'No aplica'

    origenes = {fila['origen']: fila for fila in base.values('origen').annotate(
        abiertos=Count('pk', filter=abiertos), realizados=Count('pk', filter=realizados))}
    no_registrados = [sum(fila[clave] for origen, fila in origenes.items()
                        if origen not in Solicitud.Origen.values) for clave in ('abiertos', 'realizados')]
    origen = panel(('Abiertos', 'Realizados'), [
        (tipo.label, [origenes.get(tipo, {}).get(clave, 0) for clave in ('abiertos', 'realizados')])
        for tipo in (Solicitud.Origen.EXTERNA_COMUNIDAD, Solicitud.Origen.INTERNA_MUNICIPAL)
    ] + [('Sin origen registrado', no_registrados)])

    vinculados = base.filter(organizacion__delegacion_id=delegado.delegacion_id)
    organizaciones = vinculados.values('organizacion_id', 'organizacion__nombre').annotate(total=Count('pk'))
    if vigente:
        organizaciones = organizaciones.annotate(vencidos=Count('pk', filter=abiertos & condiciones['vencida']))
    top = list(organizaciones.order_by('-total', 'organizacion__nombre', 'organizacion_id')[:5])
    for organizacion in top:
        organizacion['resto'] = top[0]['total'] - organizacion['total']
    return {'plazos': plazos, 'origen': origen, 'vencidos': vencidos, 'cierre': cierre,
            'organizaciones': top, 'total_orgs': organizaciones.count()}


def banda(entrada, hoy):
    if entrada is None:
        return 3
    dias = (hoy - timezone.localtime(entrada).date()).days
    return 3 if dias < 0 else 0 if dias <= 2 else 1 if dias <= 7 else 2


def datos_revision(delegado, periodo, hoy, vigente):
    cola = en_periodo(bandeja_revision(delegado), periodo)
    if not vigente:
        return {'evidencias': 'No aplica', 'puntajes': 'No aplica', 'revision_historica': cola.count()}
    solicitada = CorreccionActividad.objects.filter(
        actividad_id=OuterRef('pk'), estado=CorreccionActividad.Estado.SOLICITADA)
    filas = (cola.filter(Q(estado_revision__in=('evidencia', 'puntaje')) |
                         Q(estado_revision='seguimiento', tiene_correccion=True))
             .annotate(correccion_desde=Subquery(solicitada.values('solicitada_en')[:1]))
             .order_by().values_list('estado_revision', 'pendiente_desde', 'correccion_desde'))
    # En seguimiento, la fecha de evidencia no demuestra entrada a corrección.
    # Solo la solicitud en estado «solicitada» tiene aquí un hito inequívoco.
    conteos = Counter((etapa, banda(correccion if etapa == 'seguimiento' else entrada, hoy))
                      for etapa, entrada, correccion in filas.iterator())
    esperas = panel(('0–2 días', '3–7 días', '8+ días', 'Sin fecha fiable'), [
        (nombre, [conteos[etapa, i] for i in range(4)]) for etapa, nombre in ETAPAS
    ])
    return {'esperas': esperas, 'evidencias': esperas['filas'][0]['total'],
            'puntajes': esperas['filas'][1]['total']}


def contexto_agenda(delegado, _equipo, periodo, _parametros, _alcance):
    if periodo is None:
        return {'agenda': {}}
    hoy = timezone.localdate()
    vigente = periodo.abierto and periodo.fecha_inicio <= hoy <= periodo.fecha_fin
    datos = {**datos_compromisos(delegado, periodo, hoy, vigente),
             **datos_revision(delegado, periodo, hoy, vigente)}
    graficos = [
        {'id': 'plazos', 'titulo': 'Compromisos abiertos por plazo y estado', **datos['plazos']},
        {'id': 'esperas', 'titulo': 'Tiempo de espera por etapa', **datos.get('esperas', {})},
        {'id': 'origen', 'titulo': 'Origen y cierre de compromisos', **datos['origen']},
    ]
    return {'agenda': {'vigente': vigente, 'graficos': graficos, **datos}}
