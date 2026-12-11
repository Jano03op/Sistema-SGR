"""Cohortes por funcionario del equipo ya autorizado; solo lecturas agregadas."""
from collections import defaultdict
from datetime import date
from decimal import Decimal
from urllib.parse import urlencode

from django.db.models import Count, F, Q
from django.utils import timezone

from actividades.models import Evidencia, Solicitud

from .cumplimiento import redondear, total_filas
from .reconocimientos_selectores import ajuste_de_conteos, conteos_por_grupo
from .selectores import (actividades_visibles, compromisos_de, disponibilidad_por_funcionario,
                         en_periodo, filas_propias, identificador)

METRICAS = {
    'volumen': 'Actividades registradas',
    'puntuables': 'Actividades puntuables',
    'rechazo': 'Tasa de rechazo',
    'cumplimiento': 'Tasa de compromisos realizados',
}

ESTADOS_GRAFICO = {
    'aprobadas': 'Aprobadas', 'pendientes': 'Pendientes',
    'rechazadas': 'Rechazadas', 'sin-evidencia': 'Sin evidencia',
}


def estados_evidencia(base):
    grupos = defaultdict(dict)
    for persona, estado, total in base.order_by().values('funcionario_id', 'evidencia__estado').annotate(
            total=Count('pk')).values_list('funcionario_id', 'evidencia__estado', 'total'):
        grupos[persona][estado] = total
    return grupos


def estados_compromisos(base, periodo, hoy, mostrar_vencidos):
    estado = Solicitud.Estado
    abiertos = ~Q(estado__in=(estado.REALIZADO, estado.RETIRADO))
    vencidos = Q(fecha_limite__lt=hoy)
    campos = {
        'realizados': Count('pk', filter=Q(estado=estado.REALIZADO)),
        # Igual a cierre_fuera_de_plazo: usa la fecha registrada de la actividad de cierre.
        'fuera_plazo': Count('pk', filter=Q(estado=estado.REALIZADO, actividad__fecha__gt=F('fecha_limite'))),
        'retirados': Count('pk', filter=Q(estado=estado.RETIRADO)),
        'abiertos': Count('pk', filter=abiertos & ~vencidos if mostrar_vencidos else abiertos),
    }
    if mostrar_vencidos:
        campos['vencidos'] = Count('pk', filter=abiertos & vencidos)
    filas = base.order_by().filter(fecha_limite__range=(periodo.fecha_inicio, periodo.fecha_fin))
    return {fila['funcionario_id']: fila for fila in filas.values('funcionario_id').annotate(**campos)}


def tasa(numerador, denominador):
    return redondear(Decimal(numerador) * 100 / denominador) if denominador else None


def contexto_personal(delegado, equipo, periodo, parametros, alcance):
    # Conserva la validación sintáctica; el ítem solo filtra Ítems y metas.
    identificador(parametros.get('item', ''))
    metrica = parametros.get('metrica')
    if metrica not in METRICAS:
        metrica = 'volumen'
    persona_pedida = identificador(parametros.get('persona', ''))
    ids = [persona.pk for persona in equipo]
    contexto = {**alcance, 'metricas': METRICAS, 'metrica': metrica, 'titulo_metrica': METRICAS[metrica],
                'persona_descartada': persona_pedida is not None and persona_pedida not in ids}
    if periodo is None or not equipo:
        return {'personal': contexto}

    hoy = timezone.localdate()
    mostrar_vencidos = periodo.abierto and periodo.fecha_inicio <= hoy <= periodo.fecha_fin
    filtros = {'vista': 'funcionarios', 'periodo': periodo.pk}
    if alcance['cargo']:
        filtros['cargo'] = alcance['cargo'].pk
    filtros['metrica'] = metrica
    actividades = en_periodo(actividades_visibles(delegado).filter(funcionario_id__in=ids), periodo)
    evidencias = estados_evidencia(actividades)
    compromisos = estados_compromisos(compromisos_de(delegado).filter(funcionario_id__in=ids),
                                      periodo, hoy, mostrar_vencidos)
    asignaciones = filas_propias(equipo, periodo)
    disponibilidad = disponibilidad_por_funcionario(ids, periodo)
    reconocimientos = conteos_por_grupo([(pk, delegado.delegacion_id) for pk in ids], periodo)
    filas, seleccionada = [], None
    for persona in equipo:
        conteos = evidencias[persona.pk]
        aprobadas = conteos.get(Evidencia.Estado.APROBADA, 0)
        rechazadas = conteos.get(Evidencia.Estado.RECHAZADA, 0)
        decididas = aprobadas + rechazadas
        propios = asignaciones[persona.pk]
        disponibles, habiles = disponibilidad.get(persona.pk, (0, 0))
        reconocimiento = ajuste_de_conteos(total_filas(propios), reconocimientos[(persona.pk, delegado.delegacion_id)])
        comprom = compromisos.get(persona.pk, {})
        realizados, abiertos, vencidos = (comprom.get(k, 0) for k in ('realizados', 'abiertos', 'vencidos'))
        no_retirados = realizados + abiertos + vencidos
        fila = {
            'persona': persona,
            'url_contexto': '?' + urlencode({**filtros, 'persona': persona.pk}),
            'volumen': sum(conteos.values()), 'aprobadas': aprobadas, 'rechazadas': rechazadas,
            'pendientes': conteos.get(Evidencia.Estado.PENDIENTE, 0), 'sin_evidencia': conteos.get(None, 0),
            'decididas': decididas, 'rechazo': tasa(rechazadas, decididas),
            # Las filas propias ya cuentan Actividad.puntuables para cada asignación compatible.
            'puntuables': sum(fila.avance for fila in propios),
            'realizados': realizados, 'abiertos': abiertos, 'vencidos': vencidos,
            'retirados': comprom.get('retirados', 0), 'no_retirados': no_retirados,
            'cumplimiento': tasa(realizados, no_retirados),
            'tiene_meta': bool(propios), 'meta': sum(int(fila.meta) for fila in propios),
            'ausentes': habiles - disponibles, 'disponibles': disponibles, 'habiles': habiles,
            'reconocimiento': reconocimiento,
            'resultado': redondear(reconocimiento['puntaje']),
        }
        fila['valor_grafico'] = fila[metrica]
        filas.append(fila)
        if persona.pk == persona_pedida:
            if not habiles:
                # El selector omite a las personas sin ausencias hábiles.
                nominales = sum(date.fromordinal(dia).weekday() < 5 for dia in range(
                    periodo.fecha_inicio.toordinal(), periodo.fecha_fin.toordinal() + 1))
                fila.update(disponibles=nominales, habiles=nominales)
            fila.update(
                metas=propios, base_resultado=redondear(reconocimiento['base']),
                en_plazo=realizados - comprom.get('fuera_plazo', 0),
                fuera_plazo=comprom.get('fuera_plazo', 0),
                conversion=[(etapa, fila[clave], tasa(fila[clave], fila['volumen']))
                            for clave, etapa in (('volumen', 'Registradas'),
                                                 ('aprobadas', 'Evidencia aprobada'),
                                                 ('puntuables', 'Acreditadas (puntúan)'))],
            )
            seleccionada = fila
    # Conserva el orden por nombre y pk del equipo cuando los valores empatan.
    filas.sort(key=lambda fila: (fila['valor_grafico'] is None, -(fila['valor_grafico'] or 0)))
    es_tasa = metrica in ('rechazo', 'cumplimiento')
    maximo = 100 if es_tasa else max(1, max(fila['valor_grafico'] for fila in filas))
    if metrica == 'volumen':
        for fila in filas:
            fila['segmentos'] = [(clave, fila[clave.replace('-', '_')]) for clave in ESTADOS_GRAFICO]
            fila['etiqueta_evidencia'] = '; '.join(f'{ESTADOS_GRAFICO[clave]}: {n}' for clave, n in fila['segmentos'])
            fila['resto'] = maximo - fila['volumen']
    return {'personal': {**contexto, 'filas': filas, 'mostrar_vencidos': mostrar_vencidos,
                         'estados_grafico': ESTADOS_GRAFICO,
                         'maximo': maximo, 'es_tasa': es_tasa, 'seleccionada': seleccionada}}
