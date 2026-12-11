"""Inicio operativo compacto del Delegado (T1, S1–S3): datos de solo lectura.

Junta las colas de revisión canónicas, los compromisos urgentes del Tubo y el
resumen del equipo en un diccionario plano (``contexto['inicio_operativo']``)
para la plantilla compacta de T2. Ambos alias del inicio (``cuentas:inicio``
y ``agenda:dashboard``) lo reciben idéntico porque ambos pasan por
``contexto_inicio_delegado``, que ya valida el período y el cargo. El módulo
no muta registros y no amplía el alcance: todo sale del alcance del propio
Delegado con los parámetros validados por el inicio existente.

Contrato para la plantilla (T2):

- ``cola``: clave de cola elegida (``evidencia`` por defecto; valores ajenos
  vuelven a ella). Solo el parámetro ``cola`` se lee aquí, validado.
- ``colas``: las tres colas, cada una con ``clave``, ``titulo``, ``ayuda``,
  ``cantidad`` (conteo completo, no el tope de filas), ``actual`` y ``url``:
  enlace relativo ``?cola=…`` que conserva el período y el cargo validados y
  ancla en ``#mod-resolver-titulo``.
- ``filas``: hasta 5 casos más antiguos de la cola elegida, cada uno con
  ``id``, ``titulo``, ``codigo``, ``dueno``, ``url`` (pantalla real existente),
  ``accion`` y ``desde`` (fecha del estadio; ``None`` = histórica desconocida,
  al final del orden, con pk de desempate). La corrección se ordena y fecha
  por la solicitud actual (``CorreccionActividad.solicitada_en``), nunca por
  la evidencia.
- ``decisiones``: decisiones propias (evidencia + puntaje); la corrección no
  es una decisión propia.
- ``cola_abierta``: solo con período abierto; fuera de él no hay filas.
- ``url_bandeja``: la bandeja completa de revisión (S2, «Ver toda la bandeja»).
- ``compromisos``: ``filas`` (hasta 6 urgentes con la ventana configurada del
  Tubo, vencidos primero), ``vencidos`` (conteo completo del mismo conjunto),
  ``urgente`` (solo período en curso) y ``url_todos`` (El Tubo). En período
  cerrado, futuro o sin período, filas vacías y ``vencidos`` ``None``
  (desconocido, no 0): la urgencia no corresponde a un corte que ya pasó o
  que aún no llega.
- ``equipo``: ``total`` (fórmula promedio canónica del inicio, redondeada),
  ``activos`` (dotación activa del alcance), ``bajo_ritmo`` (asignaciones bajo
  el ritmo con la misma referencia por asignación y los mismos créditos reales
  al corte que el panel de Metas; ``None`` sin referencia), ``vencidos`` (el
  conteo de ``compromisos``) y ``url_dashboard`` (panel analítico con los
  filtros validados). ``asignaciones`` es el denominador del ritmo (metas
  vigentes del alcance; ``None`` sin referencia).
"""
from urllib.parse import urlencode

from django.db.models import Count, DateTimeField, F, OuterRef, Q, Subquery
from django.urls import reverse
from django.utils import timezone

from actividades.alertas import (
    aviso_plazo, cargar_configuracion, clasificar, condiciones_plazo,
)
from actividades.models import CorreccionActividad, Evidencia, Solicitud
from actividades.selectores_revision import bandeja_revision
from agenda import selectores
from agenda.cumplimiento import redondear
from agenda.dashboard_delegado_metas_datos import calendario, lecturas, resumen
from agenda.selectores import filas_propias

#: Filas visibles de la cola elegida; el conteo de cada cola es completo.
LIMITE_COLA = 5
#: Compromisos urgentes visibles; el conteo de vencidos es completo.
LIMITE_COMPROMISOS = 6
#: Etiquetas por cola según la especificación (S2).
COLAS = (
    ('evidencia', 'Por verificar', 'Evidencias por revisar'),
    ('puntaje', 'Puntaje pendiente', 'Evidencia ya revisada'),
    ('correccion', 'En corrección', 'Depende del funcionario'),
)
CLAVES_COLA = frozenset(clave for clave, _, _ in COLAS)
TEXTO_PLAZO = {'vencida': 'Vencida', 'por_vencer': 'Por vencer', 'en_plazo': 'En plazo'}


def construir_inicio_operativo(usuario, contexto, parametros=None):
    """Datos compactos del inicio del Delegado; solo lectura."""
    periodo = contexto.get('periodo')
    cargo_id = _cargo_id(contexto)
    cola = _cola_elegida(parametros)
    _, estado, _, _, _ = calendario(periodo)
    en_curso = estado == 'en_curso'
    revision = _revision(usuario, periodo if en_curso else None, cargo_id, cola)
    compromisos = _compromisos(usuario, periodo, en_curso)
    return {
        'hay_periodo': periodo is not None,
        'cerrado': periodo is not None and not periodo.abierto,
        'en_curso': en_curso,
        'periodo': periodo,
        'cola': cola,
        'colas': _colas(contexto, periodo, revision, cola),
        'filas': revision['filas'],
        'decisiones': revision['total'],
        'cola_abierta': revision['abierta'],
        'url_bandeja': reverse('actividades:cola_validacion'),
        'compromisos': compromisos,
        'equipo': _equipo(contexto, usuario, periodo, compromisos['vencidos']),
    }


# --- Cola elegida y enlaces de alcance ---------------------------------------

def _cola_elegida(parametros):
    """Solo el parámetro validado ``cola``; valores ajenos vuelven a evidencia."""
    cola = (parametros or {}).get('cola', '')
    return cola if cola in CLAVES_COLA else 'evidencia'


def _cargo_id(contexto):
    """El cargo ya validado contra los del propio equipo; '' significa todos."""
    elegido = contexto.get('cargo_actual') or ''
    return int(elegido) if elegido else None


def _url_cola(contexto, periodo, clave):
    """Enlace relativo que conserva período y cargo validados, con ancla fija."""
    partes = [f'cola={clave}']
    if periodo is not None:
        partes.append(f'periodo={periodo.pk}')
    cargo = contexto.get('cargo_actual') or ''
    if cargo:
        partes.append(f'cargo={cargo}')
    return '?' + '&'.join(partes) + '#mod-resolver-titulo'


def _colas(contexto, periodo, revision, cola):
    return [{'clave': clave, 'titulo': titulo, 'ayuda': ayuda,
             'cantidad': revision['conteos'].get(clave, 0),
             'actual': clave == cola,
             'url': _url_cola(contexto, periodo, clave)}
            for clave, titulo, ayuda in COLAS]


# --- Por resolver: colas canónicas, conteo completo, filas acotadas ----------

def _revision(usuario, periodo, cargo_id, cola, limite=LIMITE_COLA):
    """Conteos completos y filas solo de la cola elegida.

    Mismo alcance y orden canónico de la bandeja de revisión: fecha del
    estadio conocida primero, desconocidos al final, pk de desempate. La
    corrección usa la fecha documentada de la solicitud actual (estado
    SOLICITADA) en vez de la de la evidencia.
    """
    if periodo is None or not periodo.abierto:
        return {'abierta': False, 'total': 0, 'conteos': {}, 'filas': []}
    base = bandeja_revision(usuario).filter(fecha__range=(periodo.fecha_inicio,
                                                          periodo.fecha_fin))
    if cargo_id is not None:
        base = base.filter(funcionario__cargo_id=cargo_id)
    conteos = base.aggregate(
        evidencia=Count('pk', filter=Q(estado_revision='evidencia')),
        puntaje=Count('pk', filter=Q(estado_revision='puntaje')),
        correccion=Count('pk', filter=Q(espera_correccion=True)),
    )
    if cola == 'correccion':
        solicitudes = CorreccionActividad.objects.filter(
            actividad_id=OuterRef('pk'),
            estado=CorreccionActividad.Estado.SOLICITADA).order_by('-solicitada_en')
        rama = (base.annotate(_solicitada_en=Subquery(
                    solicitudes.values('solicitada_en')[:1],
                    output_field=DateTimeField()))
                .filter(espera_correccion=True)
                .order_by(F('_solicitada_en').asc(nulls_last=True), 'pk'))
        fecha_clave = '_solicitada_en'
    else:
        rama = base.filter(estado_revision=cola)
        fecha_clave = 'pendiente_desde'
    filas = [fila for fila in (_fila_revision(actividad, cola, fecha_clave)
                               for actividad in rama[:limite])
             if fila is not None]
    return {'abierta': True,
            'total': (conteos.get('evidencia') or 0) + (conteos.get('puntaje') or 0),
            'conteos': conteos, 'filas': filas}


def _fila_revision(actividad, clave, fecha_clave):
    """Una fila por decisión pendiente, con la pantalla autorizada existente."""
    if clave == 'puntaje':
        url = reverse('actividades:revisar_puntaje', args=[actividad.pk])
        accion = 'Decidir puntaje'
    elif clave == 'correccion':
        url = reverse('actividades:historial_actividad', args=[actividad.pk])
        accion = 'Ver seguimiento'
    else:
        evidencia = getattr(actividad, 'evidencia', None)
        if evidencia is None:
            return None
        url = reverse('actividades:validar', args=[evidencia.pk])
        accion = 'Revisar evidencia'
    return {'id': actividad.pk, 'titulo': actividad.descripcion,
            'codigo': actividad.codigo,
            'dueno': actividad.funcionario.get_full_name(),
            'url': url, 'accion': accion,
            'desde': getattr(actividad, fecha_clave, None)}


# --- Próximos compromisos: urgencia del Tubo, solo período en curso ----------

def _compromisos(usuario, periodo, en_curso, limite=LIMITE_COMPROMISOS):
    """Urgentes con la ventana configurada del Tubo y vencidos del conjunto.

    El alcance canónico de «Mis compromisos» ya excluye otra delegación; aquí
    se apartan realizados y retirados y se acota a las fechas límite del
    período elegido. En un período cerrado, futuro o sin período no hay
    urgencia ni conteo (``vencidos`` ``None``, no 0).
    """
    url_todos = f"{reverse('agenda:tubo')}?seccion=compromisos"
    if not en_curso:
        return {'filas': [], 'vencidos': None, 'urgente': False,
                'url_todos': url_todos}
    configuracion = cargar_configuracion()
    hoy = timezone.localdate()
    cohorte = (selectores.compromisos_de(usuario)
               .exclude(estado__in=(Solicitud.Estado.REALIZADO,
                                    Solicitud.Estado.RETIRADO))
               .filter(fecha_limite__range=(periodo.fecha_inicio, periodo.fecha_fin)))
    condiciones = condiciones_plazo(configuracion, hoy=hoy)
    urgentes = cohorte.filter(condiciones['vencida'] | condiciones['por_vencer'])
    filas = [_fila_compromiso(solicitud, configuracion, hoy)
             for solicitud in urgentes.select_related('funcionario')
             .order_by('fecha_limite', 'pk')[:limite]]
    return {'filas': filas,
            'vencidos': cohorte.filter(condiciones['vencida']).count(),
            'urgente': True, 'url_todos': url_todos}


def _fila_compromiso(solicitud, configuracion, hoy):
    tipo = clasificar(solicitud.fecha_limite, solicitud.estado,
                      configuracion=configuracion, hoy=hoy)
    aviso = aviso_plazo(solicitud.fecha_limite, solicitud.estado,
                        configuracion=configuracion, hoy=hoy)
    return {'codigo': solicitud.codigo, 'titulo': solicitud.descripcion,
            'dueno': solicitud.funcionario.get_full_name(),
            'fecha': solicitud.fecha_limite,
            'texto_plazo': TEXTO_PLAZO.get(tipo, ''),
            'texto': (aviso or {}).get('mensaje', ''),
            'url': reverse('actividades:solicitud_detalle', args=[solicitud.pk])}


# --- Resumen del equipo: fórmula canónica y ritmo del panel de Metas ---------

def _equipo(contexto, usuario, periodo, vencidos):
    """Cifras breves de solo lectura; reutiliza el total canónico del inicio."""
    personas = [entrada['funcionario'] for entrada in (contexto.get('equipo') or [])]
    filtros = {}
    if periodo is not None:
        filtros['periodo'] = periodo.pk
    cargo = contexto.get('cargo_actual') or ''
    if cargo:
        filtros['cargo'] = cargo
    url = reverse('agenda:dashboard_analitico')
    ritmo = _bajo_ritmo(usuario, personas, periodo)
    return {'total': redondear(contexto.get('total') or 0) if periodo is not None else None,
            'activos': len(personas),
            'bajo_ritmo': None if ritmo is None else ritmo['bajo_ritmo'],
            'asignaciones': None if ritmo is None else ritmo['asignaciones'],
            'vencidos': vencidos,
            'url_dashboard': url + ('?' + urlencode(filtros) if filtros else '')}


def _bajo_ritmo(delegado, personas, periodo):
    """Resumen de ritmo del panel de Metas para el alcance; ``None`` sin ref.

    Misma meta ajustada por asignación, misma referencia de días hábiles
    (``meta * transcurridos // habiles``) y los mismos créditos reales al
    corte; nada histórico inventado y ninguna consulta por fila. ``None``
    significa referencia desconocida (sin período o período futuro), nunca 0.
    """
    if periodo is None:
        return None
    corte, estado, habiles, transcurridos, _ = calendario(periodo)
    if transcurridos is None or not habiles:
        return None
    propias = filas_propias(personas, periodo)
    _, creditos, _ = lecturas(delegado, periodo, propias, corte, False)
    filas = []
    for persona in personas:
        for fila in propias.get(persona.pk, ()):
            meta, avance = int(fila.meta), sum(creditos[persona.pk, fila.item.pk].values())
            referencia = meta * transcurridos // habiles
            filas.append({'meta': meta, 'meta_original': meta, 'avance': avance,
                          'falta': max(0, meta - avance),
                          'cubierto': min(meta, avance),
                          'referencia': referencia,
                          'brecha': max(0, referencia - avance)})
    return resumen(filas, True, False)
