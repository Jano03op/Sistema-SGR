"""Lecturas del dashboard analítico; no modifica metas ni decisiones."""
from urllib.parse import urlencode

from indicadores.models import Periodo
from indicadores.permisos import actor_activo
from cuentas.validadores import Rol

from .dashboard_delegado_agenda import contexto_agenda
from .dashboard_delegado_metas import contexto_metas
from .dashboard_delegado_personal import contexto_personal
from .selectores import identificador, periodo_consulta, personal_activo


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
        'vista_metas': vista == 'metas',
        'delegacion': delegado.delegacion,
        'periodo': periodo,
        'periodos': Periodo.objects.order_by('-fecha_inicio', '-pk'),
        'pestanas': pestanas,
        'plantilla_vista': plantilla,
        **construir(delegado, equipo, periodo, parametros, alcance),
    }
