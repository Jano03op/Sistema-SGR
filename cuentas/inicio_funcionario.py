"""Contexto canónico de solo lectura para el Inicio del Funcionario (T1, S1–S4).

Compone la misma ficha resumen que usa la vista ``agenda:perfil`` —a través de
``agenda.ficha_coordinador.ficha(usuario, periodo, actor=usuario)``—, el cupo
diario compartido del servicio canónico de admisión (sin inicializar contadores),
la ausencia activa del día y las lecturas propias de actividades y compromisos.
No duplica reglas de plazo, cupo ni metas, y ningún GET escribe registros.

Contrato de ``respuesta.context['inicio_funcionario']`` para la presentación T2:

- ``fecha``: fecha local del corte (``timezone.localdate``).
- ``periodo`` / ``periodo_abierto`` / ``periodo_en_curso``: período activo y su
  estado canónico de calendario; sin período abierto no hay urgencia ni avance.
- ``cupo``: ``disponibles``, ``usados``, ``limite``, ``lleno``, ``texto``
  («X de Y disponibles hoy»), ``tooltip`` y ``mostrar_tooltip`` (siempre True).
- ``ausencia_activa``: ausencia vigente a la fecha de corte o ``None``.
- ``ingresos``: ``actividad`` y ``compromiso``, cada uno con ``etiqueta``,
  ``url`` existente, ``deshabilitado`` y ``tooltip``. Ambos se deshabilitan con
  cupo agotado o ausencia activa.
- ``acciones``: lista ordenada de las cuatro tarjetas —``corregir``,
  ``por_validar``, ``sin_evidencia``, ``compromisos``— con ``etiqueta``,
  ``cantidad`` completa y ``url`` canónica prefiltrada (Mis actividades o El
  Tubo) que devuelve exactamente esas filas.
- ``urgentes``: hasta cinco pendientes mezclados con prioridad de urgencia:
  compromisos vencidos, actividades rechazadas, compromisos por vencer y
  actividades sin evidencia. Cada ítem expone ``tipo`` (``actividad`` o
  ``compromiso``), ``urgencia``, ``id``, ``codigo``, ``titulo``, ``fecha``,
  ``fecha_limite``, ``texto_plazo``, ``texto``, ``accion`` y ``url`` real.
- ``total_compromisos_urgentes``: conteo completo de compromisos propios
  vencidos o próximos a vencer dentro del período activo.
- ``progreso``: ``total``, ``reconocimiento``, ``periodo`` y ``url`` a
  ``agenda:perfil`` con el período elegido.

Además, el contexto de respuesta conserva las claves legadas del inicio
(``periodo``, ``total``, ``filas``, ``conteos``, ``cupo_diario``,
``ausencia_activa``) y publica las claves canónicas de la ficha (``persona``,
``delegacion``, ``filas_meta``, ``reconocimiento``, ``cumplimiento_cargo``,
``ausencias_periodo``, ``dias_ausencia``, ``ajuste_metas``,
``registros_reconocimiento``, ``motivos_ausencia``, ``ver_ausencias``,
``ver_registros``).
"""
from datetime import date, timedelta
from urllib.parse import urlencode

from django.urls import reverse
from django.utils import timezone

from actividades.alertas import (
    aviso_plazo, cargar_configuracion, clasificar, condiciones_plazo,
)
from actividades.cupos import resumen_cupo_diario
from actividades.models import Actividad, Evidencia, Solicitud
from agenda import ficha_coordinador as ficha_funcionario
from agenda.dashboard_delegado_metas_datos import calendario
from agenda.selectores import compromisos_de, en_periodo
from cuentas.models import ausencia_activa

#: Filas máximas de la bandeja rápida del día.
LIMITE_URGENTES = 5
TOOLTIP_CUPO = 'Límite diario compartido entre actividades y compromisos de El Tubo'
TEXTO_PLAZO = {'vencida': 'Vencida', 'por_vencer': 'Por vencer'}


def _url_mis_actividades(estado, periodo):
    parametros = {'estado': estado}
    if periodo is not None:
        parametros['periodo'] = periodo.pk
    return f"{reverse('actividades:mis_actividades')}?{urlencode(parametros)}"


def _url_compromisos(usuario, periodo, configuracion, hoy, en_curso):
    """Destino del Tubo con los mismos límites y alcance propio del contexto.

    La combinación usa filtros existentes y semánticamente exactos: abiertos
    (no realizados), rango de fecha límite y responsable propio. En un período
    en curso el rango coincide con el del cálculo; sin período activo se usa un
    rango válido sin coincidencias para no mostrar solicitudes de cortes cerrados.
    """
    parametros = {
        'seccion': 'tubo',
        'solicitud_urgencia': 'abiertas',
        'solicitud_funcionario': usuario.pk,
        'cargo': '',
    }
    if en_curso and periodo is not None:
        hasta = min(periodo.fecha_fin, hoy + timedelta(days=configuracion.dias_anticipacion))
        parametros['solicitud_desde'] = periodo.fecha_inicio.isoformat()
        parametros['solicitud_hasta'] = hasta.isoformat()
    else:
        parametros['solicitud_desde'] = date.max.isoformat()
    return f"{reverse('agenda:tubo')}?{urlencode(parametros)}"


def _tooltip_ingreso(cupo_lleno, ausencia, limite):
    motivos = []
    if cupo_lleno:
        motivos.append(
            f'Ha alcanzado el límite diario compartido de {limite} registros; '
            'podrá ingresar nuevamente mañana.')
    if ausencia is not None:
        motivos.append('Mantiene una ausencia justificada activa; no es posible ingresar registros.')
    return ' '.join(motivos)


def _accion_correccion(actividad):
    correccion = actividad.correccion_activa
    if correccion is not None and correccion.estado == 'solicitada':
        return 'Corregir', reverse('actividades:reenviar_correccion', args=[actividad.pk])
    return 'Corregir', reverse('actividades:corregir', args=[actividad.evidencia.pk])


def _item_actividad(actividad, urgencia):
    if urgencia == 'rechazada':
        accion, url = _accion_correccion(actividad)
    else:
        accion = 'Subir evidencia'
        url = reverse('actividades:entregar', args=[actividad.pk])
    return {
        'tipo': 'actividad', 'urgencia': urgencia, 'id': actividad.pk,
        'codigo': actividad.codigo, 'titulo': actividad.descripcion,
        'fecha': actividad.fecha, 'fecha_limite': None,
        'texto_plazo': '', 'texto': '', 'accion': accion, 'url': url,
    }


def _item_compromiso(solicitud, configuracion, hoy):
    urgencia = clasificar(solicitud.fecha_limite, solicitud.estado,
                          configuracion=configuracion, hoy=hoy)
    aviso = aviso_plazo(solicitud.fecha_limite, solicitud.estado,
                        configuracion=configuracion, hoy=hoy)
    return {
        'tipo': 'compromiso', 'urgencia': urgencia, 'id': solicitud.pk,
        'codigo': solicitud.codigo, 'titulo': solicitud.descripcion,
        'fecha': solicitud.fecha_limite, 'fecha_limite': solicitud.fecha_limite,
        'texto_plazo': TEXTO_PLAZO.get(urgencia, ''),
        'texto': (aviso or {}).get('mensaje', ''),
        'accion': 'Ver en El Tubo',
        'url': reverse('actividades:solicitud_detalle', args=[solicitud.pk]),
    }


def _urgentes(usuario, periodo, configuracion, condiciones, hoy, en_curso):
    """Hasta cinco pendientes propios: urgencia, luego fecha y pk."""
    entrada = []
    total_compromisos = 0
    if en_curso and periodo is not None:
        base = (compromisos_de(usuario)
                .filter(funcionario=usuario)
                .exclude(estado__in=(Solicitud.Estado.REALIZADO, Solicitud.Estado.RETIRADO))
                .filter(fecha_limite__range=(periodo.fecha_inicio, periodo.fecha_fin)))
        urgentes = base.filter(condiciones['vencida'] | condiciones['por_vencer'])
        total_compromisos = urgentes.count()
        for solicitud in urgentes.filter(condiciones['vencida']).order_by(
                'fecha_limite', 'pk')[:LIMITE_URGENTES]:
            item = _item_compromiso(solicitud, configuracion, hoy)
            entrada.append(((0, item['fecha_limite'], solicitud.pk), item))
        for solicitud in urgentes.filter(condiciones['por_vencer']).order_by(
                'fecha_limite', 'pk')[:LIMITE_URGENTES]:
            item = _item_compromiso(solicitud, configuracion, hoy)
            entrada.append(((2, item['fecha_limite'], solicitud.pk), item))

    if periodo is not None:
        actividades = (en_periodo(Actividad.objects.filter(funcionario=usuario), periodo)
                       .select_related('evidencia', 'item').prefetch_related('correcciones'))
        rechazadas = actividades.filter(evidencia__estado=Evidencia.Estado.RECHAZADA)
        for actividad in rechazadas.order_by('fecha', 'pk')[:LIMITE_URGENTES]:
            item = _item_actividad(actividad, 'rechazada')
            entrada.append(((1, item['fecha'], actividad.pk), item))
        sin_evidencia = actividades.filter(evidencia__isnull=True)
        for actividad in sin_evidencia.order_by('fecha', 'pk')[:LIMITE_URGENTES]:
            item = _item_actividad(actividad, 'sin_evidencia')
            entrada.append(((3, item['fecha'], actividad.pk), item))

    entrada.sort(key=lambda par: par[0])
    return [item for _, item in entrada[:LIMITE_URGENTES]], total_compromisos


def construir_inicio_funcionario(usuario, periodo, *, hoy=None):
    """Contexto completo del Inicio del Funcionario; solo lectura."""
    hoy = hoy or timezone.localdate()
    ficha = ficha_funcionario.ficha(usuario, periodo, actor=usuario)
    cupo = resumen_cupo_diario(usuario.pk)
    limite = cupo['limite']
    disponibles = cupo['restantes']
    usados = max(0, limite - disponibles)
    lleno = disponibles <= 0
    ausencia = ausencia_activa(usuario, fecha=hoy)
    configuracion = cargar_configuracion()
    condiciones = condiciones_plazo(configuracion, hoy=hoy)
    _, estado_periodo, _, _, _ = calendario(periodo)
    en_curso = estado_periodo == 'en_curso'
    urgentes, total_compromisos = _urgentes(
        usuario, periodo, configuracion, condiciones, hoy, en_curso)

    tooltip_ingreso = _tooltip_ingreso(lleno, ausencia, limite)
    deshabilitado = lleno or ausencia is not None
    url_perfil = reverse('agenda:perfil')
    if periodo is not None:
        url_perfil += f'?periodo={periodo.pk}'
    acciones = [
        {'clave': 'corregir', 'etiqueta': 'Evidencias a corregir',
         'cantidad': ficha['conteos']['rechazadas'],
         'url': _url_mis_actividades('rechazada', periodo)},
        {'clave': 'por_validar', 'etiqueta': 'Por validar',
         'cantidad': ficha['conteos']['pendientes'],
         'url': _url_mis_actividades('pendiente', periodo)},
        {'clave': 'sin_evidencia', 'etiqueta': 'Sin evidencia',
         'cantidad': ficha['conteos']['sin_evidencia'],
         'url': _url_mis_actividades('sin_evidencia', periodo)},
        {'clave': 'compromisos', 'etiqueta': 'Compromisos próximos / vencidos',
         'cantidad': total_compromisos,
         'url': _url_compromisos(usuario, periodo, configuracion, hoy, en_curso)},
    ]
    inicio = {
        'fecha': hoy,
        'periodo': periodo,
        'periodo_abierto': bool(periodo and periodo.abierto),
        'periodo_en_curso': en_curso,
        'cupo': {
            'disponibles': disponibles,
            'usados': usados,
            'limite': limite,
            'lleno': lleno,
            'texto': f'{disponibles} de {limite} disponibles hoy',
            'tooltip': TOOLTIP_CUPO,
            'mostrar_tooltip': True,
        },
        'ausencia_activa': ausencia,
        'ingresos': {
            'actividad': {
                'etiqueta': '+ Registrar actividad',
                'url': reverse('actividades:actividad_realizada'),
                'deshabilitado': deshabilitado,
                'tooltip': tooltip_ingreso,
            },
            'compromiso': {
                'etiqueta': '+ Ingresar compromiso',
                'url': reverse('actividades:compromiso_nuevo'),
                'deshabilitado': deshabilitado,
                'tooltip': tooltip_ingreso,
            },
        },
        'acciones': acciones,
        'urgentes': urgentes,
        'total_compromisos_urgentes': total_compromisos,
        'progreso': {
            'total': ficha['total'],
            'reconocimiento': ficha['reconocimiento'],
            'periodo': periodo,
            'url': url_perfil,
        },
    }
    # Contrato legado del inicio + payload canónico de la ficha en el contexto.
    return {**ficha, 'periodo': periodo, 'cupo_diario': cupo,
            'ausencia_activa': ausencia, 'inicio_funcionario': inicio}
