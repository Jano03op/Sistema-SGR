"""Ítems y metas del dashboard del delegado (solo lectura).

Contrato para la plantilla: total cubre todo período/cargo; detalle e items usan
conjuntos de asignaciones y cada item tiene item_ids, item representante y url.
Asignaciones contiene filas individuales filtradas por solo_brecha; persona e item
son los originales; ausentes cuenta días hábiles. meta es la ajustada, avance son
créditos al corte, falta es al cierre y brecha es al ritmo (None sin referencia).
En total y detalle, bajo_ritmo/asignaciones es el numerador/denominador del KPI;
sin_meta_total es global. barra contiene porcentajes enteros: acreditadas es el
ancho cubierto, pendientes es ancho adicional y referencia es posición de marca.
Sin denominador o ritmo, barra es None. Pendientes y revision_url son None fuera
de en_curso; la URL apunta a la cola general (alcance mayor que el conteo).
estado_periodo distingue sin_periodo, futuro, en_curso, cerrado y reconstruccion.
reconstruccion expone dominio inicio/fin, corte/x_corte, ancho/alto en SVG y maximo
en créditos (y=0; y=alto es cero créditos). Sus filas son solo fechas reales;
trazo_referencia es la referencia descriptiva, no historia (None sin ritmo).
"""
from collections import defaultdict
from urllib.parse import urlencode

from django.urls import reverse

from .dashboard_delegado_metas_datos import calendario, grafico, lecturas, resumen
from .selectores import disponibilidad_por_funcionario, filas_propias, identificador


ORDENES = {'brecha': 'Brecha al corte', 'evidencias': 'Evidencias por revisar',
           'cierre': 'Faltan para el cierre'}


def _semaforo_pct(avance, meta):
    """Porcentaje entero y nivel del semáforo institucional (0–120 %) para una fila."""
    if not meta:
        return None, '', None
    pct = 100 * avance // meta
    nivel = 'rojo' if pct < 50 else 'ambar' if pct < 80 else 'verde'
    return pct, nivel, max(0, pct - 100)


def contexto_metas(delegado, equipo, periodo, parametros, alcance):
    item_pedido = identificador(parametros.get('item', ''))
    orden = parametros.get('orden', 'brecha')
    if orden not in ORDENES:
        orden = 'brecha'
    solo_brecha = parametros.get('solo_brecha') == '1'
    corte, estado, habiles, transcurridos, restantes = calendario(periodo)
    ritmo, revisar = transcurridos is not None, estado == 'en_curso'
    propias = filas_propias(equipo, periodo) if periodo else {}
    originales, creditos, pendientes = lecturas(delegado, periodo, propias, corte, revisar)
    disponibilidad = disponibilidad_por_funcionario([persona.pk for persona in equipo], periodo)
    por_nombre, por_persona = defaultdict(list), defaultdict(list)
    todas = []
    for persona in equipo:
        disponibles, dias = disponibilidad.get(persona.pk, (0, 0))
        for fila in propias.get(persona.pk, ()):
            par = persona.pk, fila.item.pk
            meta, avance = int(fila.meta), sum(creditos[par].values())
            referencia = meta * transcurridos // habiles if ritmo else None
            datos = {'persona': persona, 'item': fila.item, 'tiene_meta': True,
                     'meta_original': originales[par], 'meta': meta, 'avance': avance,
                     'falta': max(0, meta - avance), 'cubierto': min(meta, avance),
                     'referencia': referencia, 'brecha': max(0, referencia - avance) if ritmo else None,
                     'pct': _semaforo_pct(avance, meta)[0], 'nivel': _semaforo_pct(avance, meta)[1],
                     'extra': _semaforo_pct(avance, meta)[2],
                     'pendientes': pendientes[par] if revisar else None, 'ausentes': dias - disponibles}
            datos.update(resumen([datos], ritmo, revisar))
            todas.append(datos)
            por_nombre[fila.item.nombre].append(datos)

    items = []
    for filas in por_nombre.values():
        miembros = {fila['item'].pk: fila['item'] for fila in filas}
        representante = miembros[min(miembros)]
        filtros = {'periodo': periodo.pk}
        if alcance['cargo']:
            filtros['cargo'] = alcance['cargo'].pk
        filtros.update(orden=orden, item=representante.pk)
        if solo_brecha:
            filtros['solo_brecha'] = '1'
        items.append({'item': representante, 'item_ids': tuple(sorted(miembros)),
                      'url': '?' + urlencode(filtros), **resumen(filas, ritmo, revisar)})
    clave = {'brecha': 'brecha', 'evidencias': 'pendientes', 'cierre': 'falta'}[orden]
    items.sort(key=lambda fila: (-(fila[clave] or 0), fila['item'].nombre.casefold(), fila['item'].pk))
    total = resumen(todas, ritmo, revisar)
    pedido = next((fila for fila in items if item_pedido in fila['item_ids']), None)
    detalle = pedido or (items[0] if items else total)
    seleccionado = detalle.get('item')
    filas = por_nombre[seleccionado.nombre] if seleccionado else []
    for fila in filas:
        por_persona[fila['persona'].pk].append(fila)

    # Los campos históricos por persona siguen disponibles mientras migra la plantilla.
    cargos_detalle = {fila['item'].cargo_id for fila in filas}
    ids_con_meta = {fila['persona'].pk for fila in todas}
    funcionarios, sin_meta = [], []
    for persona in equipo if periodo else ():
        disponibles, dias = disponibilidad.get(persona.pk, (0, 0))
        propias_detalle = por_persona.get(persona.pk, ())
        fila = {'persona': persona, 'tiene_meta': bool(propias_detalle), 'ausentes': dias - disponibles,
                **resumen(propias_detalle, ritmo, revisar)}
        if seleccionado is None or persona.cargo_id in cargos_detalle:
            funcionarios.append(fila)
        if persona.pk not in ids_con_meta:
            sin_meta.append(fila)

    return {'metas': {
        **alcance,
        'opciones_items': [fila['item'] for fila in items], 'item': seleccionado, 'items': items,
        'total': total, 'detalle': detalle, 'funcionarios': funcionarios,
        'con_meta': [fila for fila in funcionarios if fila['tiene_meta']], 'sin_meta': sin_meta,
        'sin_meta_total': len(sin_meta) if periodo else None,
        'asignaciones': [fila for fila in filas if not solo_brecha or (fila['brecha'] or 0) > 0],
        'orden': orden, 'ordenes': ORDENES, 'solo_brecha': solo_brecha,
        'estado_periodo': estado, 'corte': corte, 'cierre': periodo.fecha_fin if periodo else None,
        'dias_habiles_restantes': restantes,
        'revision_url': reverse('actividades:cola_validacion') + '?estado=evidencia' if revisar else None,
        'reconstruccion': grafico(periodo, corte, filas, creditos, detalle['referencia'], habiles),
        'filtros_descartados': alcance['filtros_descartados'] or bool(item_pedido and pedido is None),
    }}
