"""Ítems y metas del dashboard del delegado (solo lectura)."""
from collections import Counter, defaultdict
from itertools import accumulate

from django.db.models import Count

from actividades.models import Actividad

from .selectores import disponibilidad_por_funcionario, en_periodo, filas_propias, identificador


def avance_por_fecha(periodo, item, funcionarios):
    """Reconstruye créditos actuales por fecha, nunca por estado histórico."""
    esperados = {fila['persona'].pk: fila['avance'] for fila in funcionarios if fila['tiene_meta']}
    if not periodo or not item or not sum(esperados.values()):
        return None
    # Acota la consulta y la tabla a un año de fechas dentro del período seleccionado.
    if (periodo.fecha_fin - periodo.fecha_inicio).days >= 366:
        return None
    actividades = Actividad.objects.filter(funcionario_id__in=esperados, item_id=item.pk)
    grupos = (Actividad.puntuables(en_periodo(actividades, periodo)).order_by()
              .values_list('funcionario_id', 'fecha').annotate(n=Count('pk')))
    por_fecha, por_persona = Counter(), Counter()
    for persona, fecha, total in grupos:
        por_fecha[fecha] += total
        por_persona[persona] += total
    if any(por_persona[persona] != total for persona, total in esperados.items()):
        return None
    fechas = sorted(por_fecha.items())
    acumulados = [(fecha, total, acumulado) for (fecha, total), acumulado
                  in zip(fechas, accumulate(total for _, total in fechas))]
    # Un escalón por fecha real; sin extender la curva después del último crédito.
    inicio, fin = fechas[0][0], fechas[-1][0]
    dias = (fin - inicio).days or 1
    puntos = ['M 0 100']
    for fecha, _, acumulado in acumulados:
        x = 400 * (fecha - inicio).days // dias
        y = 100 - 100 * acumulado // acumulados[-1][2]
        puntos.append(f'H {x} V {y}')
    return {'filas': acumulados, 'trazo': ' '.join(puntos), 'inicio': inicio, 'fin': fin}


def resumen(filas):
    return {
        'meta': sum(int(fila.meta) for fila in filas),
        'avance': sum(fila.avance for fila in filas),
        'falta': sum(int(fila.falta) for fila in filas),
        'cubierto': sum(int(fila.meta - fila.falta) for fila in filas),
    }


def contexto_metas(_delegado, equipo, periodo, parametros, alcance):
    item_pedido = identificador(parametros.get('item', ''))
    propias = filas_propias(equipo, periodo) if periodo else {}
    por_item = defaultdict(list)
    for filas in propias.values():
        for fila in filas:
            por_item[fila.item.pk].append(fila)
    opciones = sorted((filas[0].item for filas in por_item.values()),
                      key=lambda item: (item.nombre.casefold(), item.pk))
    seleccionado = next((item for item in opciones if item.pk == item_pedido), None)
    items = [{'item': item, **resumen(por_item[item.pk])} for item in opciones]
    items.sort(key=lambda fila: -fila['falta'])
    total = resumen([fila for filas in propias.values() for fila in filas])
    detalle = next((fila for fila in items if fila['item'] == seleccionado), total)

    if seleccionado:
        equipo = [persona for persona in equipo if persona.cargo_id == seleccionado.cargo_id]
    disponibilidad = disponibilidad_por_funcionario([persona.pk for persona in equipo], periodo)
    funcionarios = []
    if periodo:
        for persona in equipo:
            filas = [fila for fila in propias[persona.pk]
                     if seleccionado is None or fila.item.pk == seleccionado.pk]
            disponibles, habiles = disponibilidad.get(persona.pk, (0, 0))
            funcionarios.append({'persona': persona, 'tiene_meta': bool(filas),
                                 'ausentes': habiles - disponibles, **resumen(filas)})

    con_meta = [fila for fila in funcionarios if fila['tiene_meta']]
    return {
        'metas': {
            **alcance,
            'opciones_items': opciones, 'item': seleccionado, 'items': items,
            'total': total, 'detalle': detalle, 'funcionarios': funcionarios,
            'con_meta': con_meta, 'sin_meta': [fila for fila in funcionarios if not fila['tiene_meta']],
            'reconstruccion': avance_por_fecha(periodo, seleccionado, con_meta),
            'filtros_descartados': (alcance['filtros_descartados'] or
                                    bool(item_pedido and seleccionado is None)),
        },
    }
