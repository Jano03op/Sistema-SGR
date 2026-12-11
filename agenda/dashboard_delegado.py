"""Lecturas del dashboard analítico; no modifica metas ni decisiones."""
from collections import defaultdict

from indicadores.models import Periodo
from indicadores.permisos import actor_activo
from cuentas.validadores import Rol

from .selectores import (
    disponibilidad_por_funcionario, filas_propias, identificador, periodo_consulta,
    personal_activo,
)


def resumen(filas):
    return {
        'meta': sum(int(fila.meta) for fila in filas),
        'avance': sum(fila.avance for fila in filas),
        'falta': sum(int(fila.falta) for fila in filas),
    }


def contexto_metas(personal, periodo, parametros):
    cargo_pedido = identificador(parametros.get('cargo', ''))
    item_pedido = identificador(parametros.get('item', ''))
    cargos = {persona.cargo_id: persona.cargo for persona in personal if persona.cargo_id}
    cargo = cargos.get(cargo_pedido)
    equipo = [persona for persona in personal if cargo is None or persona.cargo_id == cargo.pk]
    propias = filas_propias(equipo, periodo) if periodo else {}
    por_item = defaultdict(list)
    for filas in propias.values():
        for fila in filas:
            por_item[fila.item.pk].append(fila)
    opciones = sorted((filas[0].item for filas in por_item.values()),
                      key=lambda item: (item.nombre.casefold(), item.pk))
    seleccionado = next((item for item in opciones if item.pk == item_pedido), None)
    visibles = [seleccionado] if seleccionado else opciones
    items = [{'item': item, **resumen(por_item[item.pk])} for item in visibles]
    for fila in items:
        # Una actividad que excede su meta individual no llena otra asignación.
        fila['cubierto'] = fila['meta'] - fila['falta']
    items.sort(key=lambda fila: -fila['falta'])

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

    return {
        'cargos': sorted(cargos.values(), key=lambda c: (c.nombre.casefold(), c.pk)),
        'opciones_items': opciones, 'cargo': cargo, 'item': seleccionado, 'items': items,
        'funcionarios': funcionarios,
        'filtros_descartados': bool((cargo_pedido and cargo is None) or
                                   (item_pedido and seleccionado is None)),
    }


def contexto_dashboard(usuario, parametros):
    delegado = actor_activo(usuario, Rol.DELEGADO)
    periodo = periodo_consulta(parametros)
    personal = list(personal_activo(delegado.delegacion_id).select_related('cargo')
                    .order_by('first_name', 'last_name', 'pk'))
    return {
        'delegacion': delegado.delegacion,
        'periodo': periodo,
        'periodos': Periodo.objects.order_by('-fecha_inicio', '-pk'),
        'metas': contexto_metas(personal, periodo, parametros),
    }
