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


def _cabecera(vista, periodo, periodos, alcance, construido):
    """Datos de presentación del encabezado compartido; no altera ninguna lectura."""
    abiertos = list(Periodo.objects.filter(abierto=True).values_list('pk', flat=True)[:2])
    periodo_por_defecto = abiertos[0] if len(abiertos) == 1 else None
    personal = construido.get('personal') or {}
    seleccionada = personal.get('seleccionada')
    conservar = []
    # ``Limpiar`` solo aparece ante un filtro distinto del valor por defecto;
    # elegir a una persona o cambiar la métrica no es filtrar.
    filtros_activos = bool(alcance['cargo']) or (
        periodo is not None and periodo.pk != periodo_por_defecto)
    if vista == 'funcionarios':
        if seleccionada:
            conservar.append({'nombre': 'persona', 'valor': seleccionada['persona'].pk})
        if personal.get('metrica'):
            conservar.append({'nombre': 'metrica', 'valor': personal['metrica']})
    destino = {} if vista == 'metas' else {'vista': vista}
    return {
        'vista': vista,
        'periodos': periodos,
        'periodo': periodo,
        'periodo_por_defecto': periodo_por_defecto,
        'cargos': alcance['cargos'],
        'cargo': alcance['cargo'],
        'filtros_activos': filtros_activos,
        'url_limpiar': '?' + urlencode(destino),
        'conservar': conservar,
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
    periodos = Periodo.objects.order_by('-fecha_inicio', '-pk')
    construido = construir(delegado, equipo, periodo, parametros, alcance)
    return {
        'vista_agenda': vista == 'agenda',
        'vista_metas': vista == 'metas',
        'delegacion': delegado.delegacion,
        'periodo': periodo,
        'periodos': periodos,
        'pestanas': pestanas,
        'plantilla_vista': plantilla,
        **construido,
        'cabecera': _cabecera(vista, periodo, periodos, alcance, construido),
    }
