"""Lecturas del dashboard analítico; no modifica metas ni decisiones."""
from collections import defaultdict
from urllib.parse import urlencode

from indicadores.models import Periodo
from indicadores.permisos import actor_activo
from cuentas.validadores import Rol

from .dashboard_delegado_agenda import contexto_agenda
from .dashboard_delegado_personal import contexto_personal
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
        'metas': {
            **alcance,
            'opciones_items': opciones, 'item': seleccionado, 'items': items,
            'funcionarios': funcionarios,
            'filtros_descartados': (alcance['filtros_descartados'] or
                                    bool(item_pedido and seleccionado is None)),
        },
    }


VISTAS = {
    'metas': ('Ítems y metas', 'agenda/partials/dashboard_delegado_metas.html', contexto_metas),
    'funcionarios': ('Funcionarios', 'agenda/partials/dashboard_delegado_personal.html', contexto_personal),
    'agenda': ('Agenda', 'agenda/partials/dashboard_delegado_agenda.html', contexto_agenda),
}


def contexto_dashboard(usuario, parametros):
    delegado = actor_activo(usuario, Rol.DELEGADO)
    periodo = periodo_consulta(parametros)
    vista = parametros.get('vista', 'metas')
    if vista not in VISTAS:
        vista = 'metas'
    personal = [] if vista == 'agenda' else list(
        personal_activo(delegado.delegacion_id).select_related('cargo').order_by('first_name', 'last_name', 'pk'))
    cargo_pedido = None if vista == 'agenda' else identificador(parametros.get('cargo', ''))
    cargos = {persona.cargo_id: persona.cargo for persona in personal if persona.cargo_id}
    cargo = cargos.get(cargo_pedido)
    equipo = [persona for persona in personal if cargo is None or persona.cargo_id == cargo.pk]
    alcance = {
        'cargos': sorted(cargos.values(), key=lambda c: (c.nombre.casefold(), c.pk)),
        'cargo': cargo,
        'filtros_descartados': bool(cargo_pedido and cargo is None),
    }
    _, plantilla, construir = VISTAS[vista]
    filtros = {}
    if periodo:
        filtros['periodo'] = periodo.pk
    pestanas = []
    for clave, (nombre, _, _) in VISTAS.items():
        destino = {} if clave == 'metas' else {'vista': clave}
        destino.update(filtros)
        if cargo and clave != 'agenda':
            destino['cargo'] = cargo.pk
        pestanas.append({'nombre': nombre, 'actual': clave == vista, 'url': '?' + urlencode(destino)})
    return {
        'vista_agenda': vista == 'agenda',
        'delegacion': delegado.delegacion,
        'periodo': periodo,
        'periodos': Periodo.objects.order_by('-fecha_inicio', '-pk'),
        'pestanas': pestanas,
        'plantilla_vista': plantilla,
        **construir(delegado, equipo, periodo, parametros, alcance),
    }
