"""Mesa operativa del inicio del Delegado (T1, S1-S4).

Lectura pura del período elegido: reutiliza los selectores canónicos del
sistema (la bandeja de revisión del Delegado, el equipo ya calculado para el
inicio, la presence de metas del panel operativo y el alcance de compromisos
«Mis compromisos»). Nada muta registros: cada fila enlaza a una pantalla
autorizada que ya existe. Los conteos van acotados al período elegido y, si
se indicó un cargo del propio equipo, a ese cargo; se agrupan en lote, sin
consulta por fila. En un período cerrado la mesa es retrospectiva: sin colas
accionables y, en organizaciones, sin denominador ni dotación histórica
inventada. Los compromisos realizados o retirados nunca se muestran como
próximos.
"""
from django.db.models import Count, Exists, F, OuterRef, Q
from django.urls import reverse
from django.utils import timezone

from actividades.alertas import aviso_plazo, cargar_configuracion, clasificar
from actividades.models import Actividad, Evidencia, Solicitud
from actividades.selectores_revision import bandeja_revision
from agenda import selectores
from agenda.cumplimiento import nivel, promedio, redondear
from cuentas.models import Usuario
from indicadores.models import AsignacionMetaFuncionario
from organizacion.models import OrganizacionComunitaria

from .dashboard_operativo import LIMITE_DETALLE, TOPE_ESCALA

#: Filas visibles por cola de revisión; el conteo real siempre es completo.
LIMITE_COLA = 5
#: Compromisos próximos visibles en la mesa.
LIMITE_COMPROMISOS = 6

TEXTO_NIVEL = {'verde': 'Al día', 'ambar': 'Avance intermedio', 'rojo': 'Atrasado'}
TEXTO_PLAZO = {'vencida': 'Vencida', 'por_vencer': 'Por vencer', 'en_plazo': 'En plazo'}
COLOR_PLAZO = {'vencida': 'bad', 'por_vencer': 'warn', 'en_plazo': ''}

NOTA_EQUIPO = (
    'Promedio del cumplimiento individual de quienes tienen meta. «Sin meta» '
    'no significa 0 % de avance; la lista usa la dotación activa actual.')
NOTA_COMPROMISOS_VIGENTE = (
    'Vencidos primero y luego por fecha. Un compromiso realizado o retirado no '
    'se muestra como próximo.')
NOTA_COMPROMISOS_CERRADO = (
    'Período cerrado: consulta histórica de los compromisos con fecha límite '
    'en el período; no se mezclan vencimientos actuales.')
NOTA_ORG_ABIERTO = (
    'Catálogo activo de tu delegación y actividades vinculadas en el período '
    'elegido mediante la organización del registro. Sin vínculo no significa '
    'falta de atención.')
NOTA_ORG_CERRADO = (
    'Período cerrado: organizaciones con vínculo registrado en el período, '
    'sin denominador del catálogo histórico.')
AVISO_CERRADO = 'Período cerrado · Solo consulta. Las colas de decisión corresponden al período en curso y no se muestran aquí.'
AVISO_SIN_PERIODO = 'No hay un período en curso. Las colas de decisión se muestran cuando hay un período abierto; elige uno cerrado en el filtro para consulta.'
NOTA_ORG_SIN_PERIODO = 'No hay un período abierto: elige uno en el filtro para ver los vínculos registrados.'
CONSULTA_CERRADA = 'Registro disponible solo para consulta'


def construir_mesa_operativa(usuario, contexto):
    """Contexto de la mesa para el inicio del Delegado; solo lectura."""
    periodo = contexto.get('periodo')
    cargo_id = _cargo_id(contexto)
    if periodo is None:
        aviso = AVISO_SIN_PERIODO
    elif not periodo.abierto:
        aviso = AVISO_CERRADO
    else:
        aviso = ''
    return {
        'hay_periodo': periodo is not None,
        'cerrado': periodo is not None and not periodo.abierto,
        'cargo_actual': contexto.get('cargo_actual', ''),
        'periodo': periodo,
        'aviso_cerrado': aviso,
        'revision': _revision(usuario, periodo, cargo_id),
        'equipo': _equipo(contexto, periodo),
        'compromisos': _compromisos(usuario, periodo),
        'organizaciones': _organizaciones(usuario, periodo),
    }


def _cargo_id(contexto):
    """El cargo ya validado contra los del propio equipo; '' significa todos."""
    elegido = contexto.get('cargo_actual') or ''
    return int(elegido) if elegido else None


# --- Por resolver: colas de decisión del período elegido --------------------

def _revision(usuario, periodo, cargo_id, limite=LIMITE_COLA):
    """Conteos y filas por cola, con la bandeja canónica de revisión.

    Los tres conteos salen en una sola consulta; las filas acotadas solo se
    piden para las colas con pendientes. «En corrección» agrupa solo las
    correcciones solicitadas que esperan al funcionario, separadas de las
    decisiones propias: evidencia y puntaje.
    """
    if periodo is None or not periodo.abierto:
        return {'abierta': False, 'total': 0, 'colas': []}
    base = bandeja_revision(usuario).filter(fecha__range=(periodo.fecha_inicio,
                                                          periodo.fecha_fin))
    if cargo_id is not None:
        base = base.filter(funcionario__cargo_id=cargo_id)
    conteos = base.aggregate(
        evidencia=Count('pk', filter=Q(estado_revision='evidencia')),
        puntaje=Count('pk', filter=Q(estado_revision='puntaje')),
        correccion=Count('pk', filter=Q(espera_correccion=True)),
    )
    colas = []
    total = 0
    for clave, titulo, ayuda in (
        ('evidencia', 'Evidencias por revisar', 'Requieren tu revisión'),
        ('puntaje', 'Puntajes por decidir', 'Evidencia ya revisada'),
        ('correccion', 'En corrección', 'Depende del funcionario'),
    ):
        cantidad = conteos.get(clave) or 0
        filas = []
        if cantidad:
            if clave == 'correccion':
                rama = base.filter(espera_correccion=True)
            else:
                rama = base.filter(estado_revision=clave)
            filas = [fila for fila in (_fila_revision(actividad, clave)
                                       for actividad in rama[:limite])
                     if fila is not None]
        colas.append({'clave': clave, 'titulo': titulo, 'ayuda': ayuda,
                      'cantidad': cantidad, 'filas': filas})
        if clave != 'correccion':
            total += cantidad
    return {'abierta': True, 'total': total, 'colas': colas}


def _fila_revision(actividad, clave):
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
    return {'titulo': actividad.descripcion, 'codigo': actividad.codigo,
            'dueno': actividad.funcionario.get_full_name(),
            'url': url, 'accion': accion}


# --- Seguimiento del equipo: promedio de quienes tienen meta -----------------

def _filas_de_personal(personal, periodo):
    """Meta vigente y estados de evidencia de cada persona, en una consulta.

    Misma vigencia de la meta que el panel operativo (el ítem debe seguir
    correspondiendo al cargo y delegación vigentes) y alcance canónico del
    Delegado para los estados, acotados al período. La meta es existencia y
    los estados son conteos condicionales: nunca una consulta por persona.
    """
    if not personal or periodo is None:
        return {}
    asignaciones = AsignacionMetaFuncionario.objects.filter(
        funcionario_id=OuterRef('pk'), periodo=periodo,
        item__cargo_id=F('funcionario__cargo_id'),
        item__delegacion_id=F('funcionario__delegacion_id'))
    rango = Q(actividades__fecha__range=(periodo.fecha_inicio, periodo.fecha_fin))
    consulta = (Usuario.objects.filter(pk__in=[p.pk for p in personal])
                .annotate(con_meta=Exists(asignaciones),
                          pendientes=Count('actividades', distinct=True, filter=rango
                                           & Q(actividades__evidencia__estado=(
                                               Evidencia.Estado.PENDIENTE))),
                          sin_evidencia=Count('actividades', distinct=True, filter=rango
                                              & Q(actividades__evidencia__isnull=True))))
    return {fila.pk: fila for fila in consulta}


def _equipo(contexto, periodo):
    """Barras por cargo y detalle individual, con «Sin meta» aparte de 0 %.

    Reutiliza el equipo ya calculado para el inicio y consulta la presencia
    de metas en una sola pasada en lote (misma vigencia que el panel
    operativo). Ninguna persona sin meta baja el promedio del cargo.
    """
    equipo = contexto.get('equipo') or []
    personal = [entrada['funcionario'] for entrada in equipo]
    filas_personal = _filas_de_personal(personal, periodo)
    grupos = {}
    for entrada in equipo:
        funcionario = entrada['funcionario']
        grupo = grupos.setdefault(funcionario.cargo_id, {
            'cargo': funcionario.cargo, 'cantidad': 0,
            'con_meta': [], 'sin_meta': 0})
        grupo['cantidad'] += 1
        if filas_personal.get(funcionario.pk) is not None \
                and filas_personal[funcionario.pk].con_meta:
            grupo['con_meta'].append(entrada['total'])
        else:
            grupo['sin_meta'] += 1
    filas = []
    for pk in sorted(grupos, key=lambda clave: (grupos[clave]['cargo'].nombre, clave)):
        grupo = grupos[pk]
        avance = redondear(promedio(grupo['con_meta'])) if grupo['con_meta'] else None
        filas.append({
            'pk': pk, 'nombre': grupo['cargo'].nombre,
            'cantidad': grupo['cantidad'], 'con_meta': len(grupo['con_meta']),
            'sin_meta': grupo['sin_meta'],
            'texto': 'Sin meta' if avance is None else f'{avance} %',
            'ancho': round(avance * 100 / TOPE_ESCALA) if avance is not None else 0,
            'elegido': str(pk) == (contexto.get('cargo_actual') or ''),
            'url': _url_alcance(contexto, cargo=pk),
        })
    elegido = contexto.get('cargo_actual') or ''
    personas = []
    for entrada in equipo:
        funcionario = entrada['funcionario']
        if elegido and str(funcionario.cargo_id) != elegido:
            continue
        fila_persona = filas_personal.get(funcionario.pk)
        propio = fila_persona is not None and fila_persona.con_meta
        personas.append({
            'funcionario': funcionario,
            'nombre': funcionario.get_full_name(),
            'cargo': funcionario.cargo.nombre if funcionario.cargo_id else 'Sin cargo',
            'con_meta': propio,
            'total': redondear(entrada['total']) if propio else None,
            'texto_seguimiento': ('Sin meta' if not propio
                                  else TEXTO_NIVEL[nivel(entrada['total'])]),
            'pendientes': fila_persona.pendientes if fila_persona else 0,
            'sin_evidencia': fila_persona.sin_evidencia if fila_persona else 0,
            'reconocimiento': entrada['reconocimiento'],
            'url': reverse('agenda:funcionario_detalle', args=[funcionario.pk])
                   + (f'?periodo={periodo.pk}' if periodo else ''),
        })
    if elegido:
        elegido_nombre = next((fila['nombre'] for fila in filas if fila['elegido']),
                              'Cargo elegido')
    else:
        elegido_nombre = 'Todos los cargos'
    return {'filas': filas, 'personas': personas, 'nota': NOTA_EQUIPO,
            'elegido_nombre': elegido_nombre,
            'url_todos': _url_alcance(contexto, cargo=None)}


def _url_alcance(contexto, cargo):
    """Enlace profundo estable: cargo pedido (o «todos») y período elegido."""
    periodo = contexto.get('periodo')
    partes = []
    if cargo is not None:
        partes.append(f'cargo={cargo}')
    elif contexto.get('cargo_actual'):
        partes.append('cargo=')
    if periodo is not None:
        partes.append(f'periodo={periodo.pk}')
    return '?' + '&'.join(partes) if partes else '?'


# --- Próximos compromisos: reglas de plazo vigentes, sin escrituras ----------

def _compromisos(usuario, periodo, limite=LIMITE_COMPROMISOS):
    """Compromisos del alcance «Mis compromisos» del Delegado.

    Excluye realizados y retirados del listado de próximos. En un período
    abierto se listan los vencidos dentro del período y todos los futuros,
    ordenados por fecha límite; en uno cerrado, solo los del período, como
    consulta histórica con las reglas de plazo vigentes de hoy.
    """
    base = selectores.compromisos_de(usuario)
    hoy = timezone.localdate()
    configuracion = cargar_configuracion()
    cerrado = periodo is not None and not periodo.abierto
    if cerrado:
        # Historia fiel del período: los realizados entran con su estado real.
        consulta = base.filter(
            fecha_limite__range=(periodo.fecha_inicio, periodo.fecha_fin))
        titulo = 'Compromisos del período'
        nota = NOTA_COMPROMISOS_CERRADO
    else:
        # Próximos vigentes: un compromiso realizado o retirado no se muestra
        # como próximo.
        consulta = base.exclude(
            estado__in=(Solicitud.Estado.REALIZADO, Solicitud.Estado.RETIRADO))
        consulta = consulta.filter(
            fecha_limite__gte=periodo.fecha_inicio if periodo else hoy)
        titulo = 'Próximos compromisos'
        nota = NOTA_COMPROMISOS_VIGENTE
    filas = [_fila_compromiso(solicitud, configuracion, hoy, cerrado)
             for solicitud
             in consulta.select_related('funcionario')
             .order_by('fecha_limite', 'pk')[:limite]]
    return {'titulo': titulo, 'nota': nota, 'filas': filas, 'historico': cerrado,
            'url_todos': f"{reverse('agenda:tubo')}?seccion=compromisos"}


def _fila_compromiso(solicitud, configuracion, hoy, cerrado):
    """Fila de compromiso: fecha real y, en historia, su estado real sin acción.

    El detalle existente permite cambiar el estado de una solicitud, de modo
    que en un período cerrado no se ofrece esa pantalla: sugerir "cambiar" el
    pasado no es una lectura.
    """
    fila = {'codigo': solicitud.codigo, 'titulo': solicitud.descripcion,
            'dueno': solicitud.funcionario.get_full_name(),
            'fecha': solicitud.fecha_limite,
            'estado': solicitud.get_estado_display(),
            'url': '' if cerrado
            else reverse('actividades:solicitud_detalle', args=[solicitud.pk])}
    if cerrado:
        fila.update(tipo='', texto=CONSULTA_CERRADA, texto_plazo='', color='')
        return fila
    tipo = clasificar(solicitud.fecha_limite, solicitud.estado,
                      configuracion=configuracion, hoy=hoy)
    aviso = aviso_plazo(solicitud.fecha_limite, solicitud.estado,
                        configuracion=configuracion, hoy=hoy)
    fila.update(tipo=tipo, color=COLOR_PLAZO.get(tipo, ''),
                texto_plazo=TEXTO_PLAZO.get(tipo, ''),
                texto=(aviso or {}).get('mensaje', ''))
    return fila


# --- Organizaciones: catálogo propio con la FK del registro ------------------

def _organizaciones(usuario, periodo, limite=LIMITE_DETALLE):
    """Organizaciones de la propia delegación y su vínculo del período.

    El vínculo se cuenta por la FK ``Actividad.organizacion`` del registro,
    nunca por el texto del contacto, y siempre dentro de la delegación propia
    (la FK del catálogo). En un período abierto el catálogo activo de hoy es
    el denominador y las organizaciones sin vínculo se muestran como tales;
    en uno cerrado se listan solo las organizaciones con vínculo registrado,
    sin denominador. Todo sale de una sola consulta anotada por período.
    """
    delegacion_id = usuario.delegacion_id
    abierta = periodo is not None and periodo.abierto
    if not abierta:
        if periodo is None:
            return {'filas': [], 'total': 0, 'nota': NOTA_ORG_SIN_PERIODO,
                    'cerrado': False}
        vinculados = (selectores.en_periodo(
            Actividad.objects.filter(organizacion__delegacion_id=delegacion_id,
                                     organizacion_id__isnull=False,
                                     funcionario__delegacion_id=delegacion_id),
            periodo)
            .values('organizacion_id', 'organizacion__nombre',
                    'organizacion__categoria__nombre')
            .annotate(n=Count('pk'))
            .order_by('organizacion__nombre', 'organizacion_id'))
        filas_qs = list(vinculados[:limite + 1])
        total = len(filas_qs) if len(filas_qs) <= limite else vinculados.count()
        filas = [{'nombre': fila['organizacion__nombre'],
                  'categoria': fila['organizacion__categoria__nombre'] or 'Sin categoría',
                  'vinculadas': fila['n'], 'sin_vinculo': False}
                 for fila in filas_qs[:limite]]
        return {'filas': filas, 'total': total, 'nota': NOTA_ORG_CERRADO,
                'cerrado': True}
    catalogo = (OrganizacionComunitaria.objects
                .filter(delegacion_id=delegacion_id, activa=True)
                .select_related('categoria')
                .annotate(vinculadas=Count(
                    'actividades_comunales',
                    filter=Q(actividades_comunales__fecha__range=(
                        periodo.fecha_inicio, periodo.fecha_fin),
                        actividades_comunales__funcionario__delegacion_id=(
                            delegacion_id))))
                .order_by('nombre', 'pk'))
    filas_qs = list(catalogo[:limite + 1])
    total = len(filas_qs) if len(filas_qs) <= limite else catalogo.count()
    filas = [{'nombre': organizacion.nombre,
              'categoria': (organizacion.categoria.nombre
                            if organizacion.categoria_id else 'Sin categoría'),
              'vinculadas': organizacion.vinculadas,
              'sin_vinculo': not organizacion.vinculadas}
             for organizacion in filas_qs[:limite]]
    return {'filas': filas, 'total': total, 'nota': NOTA_ORG_ABIERTO,
            'cerrado': False}
