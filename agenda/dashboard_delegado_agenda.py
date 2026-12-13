"""Agregados de solo lectura de Agenda, sin filtros de equipo o cargo."""
from collections import Counter, defaultdict
from datetime import timedelta

from django.db.models import Count, F, OuterRef, Q, Subquery
from django.utils import timezone

from actividades.models import CorreccionActividad, Solicitud
from actividades.selectores_revision import bandeja_revision

from .selectores import compromisos_de, en_periodo


ESTADO = Solicitud.Estado
ABIERTOS = (ESTADO.INGRESADO, ESTADO.PENDIENTE, ESTADO.EN_PROCESO, ESTADO.POR_VERIFICAR)
ESTADOS_PLAZO = tuple(zip(('control', 'warn', 'bad', 'info'), (estado.label for estado in ABIERTOS)))
ETAPAS = (('evidencia', 'Por verificar', 'Delegado'), ('puntaje', 'Puntaje pendiente', 'Delegado'),
          ('seguimiento', 'En proceso · corrección', 'Funcionario'))


def fila_barra(columnas, nombre, subtitulo, valores):
    total = sum(valores)
    segmentos = [{'color': color, 'etiqueta': etiqueta, 'valor': valor,
                  'porcentaje': round(100 * valor / total) if total else 0}
                 for (color, etiqueta), valor in zip(columnas, valores)]
    detalle = '; '.join(f'{s["etiqueta"]} {s["valor"]}' for s in segmentos)
    return {'nombre': nombre, 'subtitulo': subtitulo, 'segmentos': segmentos, 'total': total,
            'accesible': f'{nombre}: {detalle}; total {total}'}


def panel(columnas, grupos):
    filas = [fila_barra(columnas, nombre, subtitulo, valores) for nombre, subtitulo, valores in grupos]
    maximo = max((fila['total'] for fila in filas), default=0)
    for fila in filas:
        fila['resto'] = maximo - fila['total']
    return {'columnas': columnas, 'filas': filas}


def datos_compromisos(delegado, periodo, hoy, vigente):
    origen = Solicitud.Origen
    alcance = compromisos_de(delegado).filter(fecha_limite__range=(periodo.fecha_inicio, periodo.fecha_fin)).order_by()
    base = alcance.exclude(estado=ESTADO.RETIRADO)
    abiertos = Q(estado__in=ABIERTOS)
    realizados = Q(estado=ESTADO.REALIZADO)
    comparables = realizados & Q(actividad__fecha__isnull=False, fecha_limite__isnull=False)
    totales = alcance.aggregate(
        comparables=Count('pk', filter=comparables),
        en_plazo=Count('pk', filter=comparables & Q(actividad__fecha__lte=F('fecha_limite'))),
        externos=Count('pk', filter=(abiertos | realizados) & Q(origen=origen.EXTERNA_COMUNIDAD)),
        internos=Count('pk', filter=(abiertos | realizados) & Q(origen=origen.INTERNA_MUNICIPAL)),
        abiertos=Count('pk', filter=abiertos), realizados=Count('pk', filter=realizados),
        retirados=Count('pk', filter=Q(estado=ESTADO.RETIRADO)),
    )
    n, en_plazo = totales['comparables'], totales['en_plazo']
    retiro = totales['retirados']
    distribucion = [totales['externos'], totales['internos']]
    sin_origen = totales['abiertos'] + totales['realizados'] - sum(distribucion)
    columnas = [('info', 'Externa comunidad'), ('control', 'Interna municipal')]
    if sin_origen:
        columnas.append(('muted', 'Sin origen registrado'))
        distribucion.append(sin_origen)
    resumen = fila_barra(columnas, 'Por origen', '', distribucion)

    vencida = Q(fecha_limite__lt=hoy)
    if vigente:
        # Ventana fija del gráfico de Agenda; no cambia el umbral configurado en El Tubo.
        hasta = hoy + timedelta(days=7)
        tramos = [('Vencido', 'Fecha límite pasada', vencida),
                  ('Por vencer (0–7 días)', 'Hoy o próximos 7 días', Q(fecha_limite__range=(hoy, hasta))),
                  ('En plazo', 'Más de 7 días', Q(fecha_limite__gt=hasta))]
    else:
        tramos = [('Abiertos registrados', 'Sin urgencia actual', abiertos)]
    conteos = {fila['estado']: fila for fila in base.filter(abiertos).values('estado').annotate(**{
        f'tramo{i}': Count('pk', filter=condicion) for i, (_, _, condicion) in enumerate(tramos)
    })}
    plazos = panel(ESTADOS_PLAZO, [
        (nombre, subtitulo, [conteos.get(estado, {}).get(f'tramo{i}', 0) for estado in ABIERTOS])
        for i, (nombre, subtitulo, _) in enumerate(tramos)
    ])

    vinculados = base.filter(organizacion__delegacion_id=delegado.delegacion_id)
    organizaciones = vinculados.values('organizacion_id', 'organizacion__nombre').annotate(total=Count('pk'))
    if vigente:
        organizaciones = organizaciones.annotate(vencidos=Count('pk', filter=abiertos & vencida))
    top = list(organizaciones.order_by('-total', 'organizacion__nombre', 'organizacion_id')[:5])
    total_orgs = organizaciones.count()
    otras_orgs = total_orgs - len(top)
    for org in top:
        org['resto'] = top[0]['total'] - org['total']
    return {'plazos': plazos, 'origen': resumen, 'retirados': retiro,
            'vencidos': plazos['filas'][0]['total'] if vigente else None,
            'cierre': round(100 * en_plazo / n) if n else None, 'cierres_en_plazo': en_plazo, 'comparables': n,
            'organizaciones': top, 'total_orgs': total_orgs, 'otras_orgs': otras_orgs,
            'otras_gestiones': vinculados.count() - sum(org['total'] for org in top) if otras_orgs else 0}


def mediana(valores):
    """Mediana de días; con cantidad par promedia los dos centrales (puede dar .5)."""
    orden = sorted(valores)
    if not orden:
        return None
    centro = len(orden) // 2
    if len(orden) % 2:
        return orden[centro]
    valor = (orden[centro - 1] + orden[centro]) / 2
    return valor if valor % 1 else int(valor)


def dias_espera(entrada, hoy):
    if entrada is not None:
        dias = (hoy - timezone.localtime(entrada).date()).days
        if dias >= 0:
            return dias
    return None


def datos_revision(delegado, periodo, hoy, vigente):
    cola = en_periodo(bandeja_revision(delegado), periodo)
    if not vigente:
        return {'esperas_medias': None, 'esperas_escala': None, 'evidencias': None, 'puntajes': None,
                'revision_historica': cola.count()}
    solicitada = CorreccionActividad.objects.filter(
        actividad_id=OuterRef('pk'), estado=CorreccionActividad.Estado.SOLICITADA)
    filas = (cola.filter(Q(estado_revision__in=('evidencia', 'puntaje')) |
                         Q(estado_revision='seguimiento', tiene_correccion=True))
             .annotate(correccion_desde=Subquery(solicitada.values('solicitada_en')[:1]))
             .order_by().values_list('estado_revision', 'pendiente_desde', 'correccion_desde'))
    maximos, mediciones, desconocidos, totales = {}, defaultdict(list), Counter(), Counter()
    for etapa, entrada, correccion in filas.iterator():
        # En seguimiento, solo una solicitud de corrección documenta cuándo comenzó la etapa.
        dias = dias_espera(correccion if etapa == 'seguimiento' else entrada, hoy)
        totales[etapa] += 1
        if dias is None:
            desconocidos[etapa] += 1
        else:
            mediciones[etapa].append(dias)
            maximos[etapa] = max(maximos.get(etapa, 0), dias)
    medias = [{'etapa': etapa, 'nombre': nombre, 'total': totales[etapa],
               'mediana': mediana(mediciones[etapa]), 'maximo': maximos.get(etapa),
               'desconocidos': desconocidos[etapa]} for etapa, nombre, _ in ETAPAS]
    # Escala compartida de la barra de mediana: el caso más antiguo marca el tope.
    return {'esperas_medias': medias, 'esperas_escala': max(maximos.values(), default=None),
            'evidencias': totales['evidencia'], 'puntajes': totales['puntaje']}


def contexto_agenda(delegado, _equipo, periodo, _parametros, _alcance):
    if periodo is None:
        return {'agenda': {}}
    from .dashboard_delegado_agenda_tendencias import datos_tendencias  # importe tardío: evita el ciclo
    hoy = timezone.localdate()
    vigente = periodo.abierto and periodo.fecha_inicio <= hoy <= periodo.fecha_fin
    compromisos = datos_compromisos(delegado, periodo, hoy, vigente)
    return {'agenda': {'vigente': vigente, **compromisos,
                       # Suma de los tramos ya calculados; no altera ninguna regla.
                       'plazos_total': sum(fila['total'] for fila in compromisos['plazos']['filas']),
                       **datos_revision(delegado, periodo, hoy, vigente),
                       'tendencias': datos_tendencias(delegado, periodo, hoy, vigente)}}
