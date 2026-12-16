"""Panel operativo compartido por los inicios de Administrador y Coordinador (T1, S1-S7).

Reutiliza los selectores de la agenda: las cifras del panel son las mismas que
las pantallas de detalle (``resumen_global``, ``conteos``), con la media de
cumplimiento individual que ya usa el sistema, recalculada con la dotación
activa actual (no es una instantánea histórica). Las organizaciones comunitarias
se cuentan una sola vez por período mediante la FK del catálogo; en el período
abierto ambos segmentos y el comparador usan el mismo catálogo activo de hoy y
en los cerrados se cuentan todos los registros vinculados sin denominador.
Todos los cálculos son en lote: ninguna consulta por persona ni por organización.

Los parámetros GET se acotan: un filtro inválido se ignora y el panel vuelve a
su estado por defecto (período abierto, todas las delegaciones, comparación con
el período previo más cercano) en vez de romper el inicio del rol. Las bajadas
de cada barra abren listados y desgloses agregados acotados dentro del propio
panel (máximo 25 filas), conservando el período, la delegación, la categoría y
la comparación elegidos.
"""
from urllib.parse import urlencode

from django.core.exceptions import BadRequest
from django.db.models import Count, F
from django.http import Http404
from django.urls import reverse

from actividades.models import Actividad, Evidencia
from agenda import selectores
from agenda.cumplimiento import redondear, total_filas
from indicadores.models import AsignacionMetaFuncionario, Periodo
from organizacion.models import CategoriaOrganizacion, Delegacion, OrganizacionComunitaria

COMPARAR_OFF = 'off'
SIN_EVIDENCIA = 'sin_evidencia'
LIMITE_DETALLE = 25
#: Tope del resultado individual (agenda.cumplimiento): escala de las barras.
TOPE_ESCALA = 120
FRAGMENTO_ORG = 'dos-detalle-org'
FRAGMENTO_EVIDENCIA = 'dos-detalle-evidencia'

#: Estados del panel en el orden del prototipo aprobado; el color es el token
#: del sistema que usa cada barra.
ESTADOS = (
    (Evidencia.Estado.APROBADA, 'Aprobadas', 'ok'),
    (Evidencia.Estado.PENDIENTE, 'Pendientes', 'warn'),
    (None, 'Sin evidencia', 'info'),
    (Evidencia.Estado.RECHAZADA, 'Rechazadas', 'bad'),
)
CLAVES_ESTADO = {estado or SIN_EVIDENCIA: nombre for estado, nombre, _ in ESTADOS}

NOTA_CUMPLIMIENTO = (
    'Promedio del cumplimiento individual de las metas: cada funcionario aporta '
    'su propio resultado. Una persona sin meta no equivale a 0 %. Las barras '
    'usan una escala hasta 120 %, el tope del resultado individual.')
NOTA_COMPARACION = (
    'La comparación recalcula el cumplimiento con la dotación activa actual; '
    'no es una instantánea histórica del período anterior.')
NOTA_ORG_ABIERTO = (
    'Cobertura sobre el catálogo activo de hoy: ambos segmentos y el comparador '
    'usan el mismo catálogo. El comparador histórico usa el catálogo de hoy y '
    'no es una instantánea del pasado.')
NOTA_ORG_CERRADO = (
    'Período cerrado: se cuentan todas las organizaciones con vínculo '
    'registrado, sin denominador ni cobertura del catálogo histórico.')


def _identificador_acotado(valor):
    """El identificador canónico de la agenda, sin romper el inicio si es inválido."""
    try:
        return selectores.identificador(valor)
    except BadRequest:
        return None


def _periodo_por_defecto():
    try:
        return selectores.periodo_consulta({})
    except (BadRequest, Http404):
        return None


def periodo_seleccionado(parametros):
    """El período elegido o el abierto; un parámetro inválido vuelve al abierto."""
    pk = _identificador_acotado(parametros.get('periodo', ''))
    if not pk:
        return _periodo_por_defecto()
    try:
        return selectores.periodo_consulta({'periodo': str(pk)})
    except (BadRequest, Http404):
        return _periodo_por_defecto()


def periodo_previo(periodo):
    """El período cerrado inmediatamente anterior según sus fechas."""
    if periodo is None:
        return None
    return (Periodo.objects.filter(fecha_fin__lt=periodo.fecha_inicio)
            .order_by('-fecha_fin', '-pk').first())


def _comparar_elegido(parametros, periodo):
    """El valor elegido de comparación: '' (previo cercano), 'off' o el pk de un
    período anterior; cualquier otra cosa vuelve al valor por defecto."""
    if periodo is None:
        return ''
    valor = parametros.get('comparar', '')
    if valor == COMPARAR_OFF:
        return COMPARAR_OFF
    pk = _identificador_acotado(valor)
    if pk and Periodo.objects.filter(pk=pk, fecha_fin__lt=periodo.fecha_inicio).exists():
        return str(pk)
    return ''


def _periodo_comparativo(periodo, comparar):
    """El período de comparación: el elegido si es anterior, o el previo cercano."""
    if periodo is None:
        return None
    if comparar == COMPARAR_OFF:
        return None
    if comparar:
        elegido = Periodo.objects.filter(pk=int(comparar),
                                         fecha_fin__lt=periodo.fecha_inicio).first()
        if elegido is not None:
            return elegido
    return periodo_previo(periodo)


def _opciones_comparar(periodo, comparar):
    """Opciones del comparador: todos los períodos anteriores, más «off»."""
    opciones = []
    if periodo is not None:
        previo_cercano = periodo_previo(periodo)
        for p in (Periodo.objects.filter(fecha_fin__lt=periodo.fecha_inicio)
                  .order_by('-fecha_fin', '-pk')):
            opciones.append({'valor': str(p.pk), 'nombre': p.nombre,
                             'elegido': comparar == str(p.pk)
                             or (comparar == '' and previo_cercano is not None
                                 and p.pk == previo_cercano.pk)})
    opciones.append({'valor': COMPARAR_OFF, 'nombre': 'Sin comparación',
                     'elegido': comparar == COMPARAR_OFF or not opciones})
    return opciones


def _delegacion_elegida(parametros):
    pk = _identificador_acotado(parametros.get('delegacion', ''))
    if pk is None:
        return None
    return (Delegacion.objects.filter(pk=pk)
            .values_list('pk', flat=True).first())


def _categoria_elegida(parametros):
    pk = _identificador_acotado(parametros.get('categoria', ''))
    if pk is None:
        return None
    return (CategoriaOrganizacion.objects.filter(pk=pk)
            .values_list('pk', flat=True).first())


def _delegaciones_de_alcance(delegacion_id):
    """Las delegaciones dentro del alcance elegido, en orden estable."""
    consulta = Delegacion.objects.order_by('nombre', 'pk')
    return consulta.filter(pk=delegacion_id) if delegacion_id is not None else consulta


def _actividades_del_periodo(periodo, delegacion_id=None):
    """Actividad del alcance elegido dentro del período; la delegación es la del
    funcionario que la registró, igual que en los resúmenes de la agenda."""
    consulta = selectores.en_periodo(Actividad.objects.all(), periodo)
    if delegacion_id is not None:
        consulta = consulta.filter(funcionario__delegacion_id=delegacion_id)
    return consulta


def _consultas_con_meta(periodo, personal):
    """Filas vigentes de asignaciones de ese personal en el período, en una consulta.

    Mismo criterio de vigencia que ``indicadores.asignaciones.asignaciones_de``:
    el ítem debe seguir correspondiendo al cargo y la delegación vigentes."""
    return (AsignacionMetaFuncionario.objects
            .filter(periodo=periodo, funcionario__in=personal,
                    item__cargo_id=F('funcionario__cargo_id'),
                    item__delegacion_id=F('funcionario__delegacion_id'))
            .values_list('funcionario_id', flat=True))


def _opciones_periodos(periodo):
    opciones = []
    for p in Periodo.objects.order_by('-fecha_inicio', '-pk'):
        opciones.append({'pk': p.pk, 'nombre': p.nombre,
                         'estado': 'En curso' if p.abierto else 'Cerrado',
                         'elegido': periodo is not None and p.pk == periodo.pk})
    opciones.insert(0, {'pk': None, 'nombre': 'Período abierto', 'estado': '',
                        'elegido': periodo is None})
    return opciones


def _opciones_delegaciones(delegacion_id):
    opciones = [{'pk': None, 'nombre': 'Todas las delegaciones',
                 'elegido': delegacion_id is None}]
    opciones += [{'pk': pk, 'nombre': nombre, 'elegido': pk == delegacion_id}
                 for pk, nombre in Delegacion.objects.order_by('nombre', 'pk')
                 .values_list('pk', 'nombre')]
    return opciones


def _opciones_categorias(categoria_id):
    opciones = [{'pk': None, 'nombre': 'Todas las categorías',
                 'elegido': categoria_id is None}]
    opciones += [{'pk': pk, 'nombre': nombre, 'elegido': pk == categoria_id}
                 for pk, nombre in CategoriaOrganizacion.objects
                 .order_by('nombre', 'pk').values_list('pk', 'nombre')]
    return opciones


def _url_panel(periodo, delegacion_id, categoria_id, comparar,
               delegacion_nueva=None, extras=None, fragmento=None):
    """Vínculo de bajada del panel: conserva período, delegación, categoría y
    comparación, añade los parámetros del desglose y ancla el fragmento."""
    consulta = {'periodo': periodo.pk}
    elegida = delegacion_nueva if delegacion_nueva is not None else delegacion_id
    if elegida is not None:
        consulta['delegacion'] = elegida
    if categoria_id is not None:
        consulta['categoria'] = categoria_id
    if comparar:
        consulta['comparar'] = comparar
    if extras:
        consulta.update(extras)
    url = f"{reverse('cuentas:inicio')}?{urlencode(consulta)}"
    return f'{url}#{fragmento}' if fragmento else url


def _filas_delegaciones(periodo, previo, delegacion_id, categoria_id, comparar):
    """Cumplimiento promedio de cada delegación: la misma media del sistema.

    El promedio es de resultados individuales (asignaciones y avances propios);
    ninguna persona arrastra el avance de un compañero. Las barras escalan hasta
    120 %, el tope del resultado individual, y nunca se recorta el valor real."""
    actuales = {fila['delegacion'].pk: fila
                for fila in selectores.resumen_global(periodo, delegacion_id)}
    previas = {}
    if previo is not None:
        previas = {fila['delegacion'].pk: fila
                   for fila in selectores.resumen_global(previo, delegacion_id)}
    filas = []
    for pk, actual in actuales.items():
        anterior = previas.get(pk)
        porcentaje = redondear(actual['total'])
        diferencia = (porcentaje - redondear(anterior['total'])) if anterior else None
        filas.append({
            'pk': pk, 'nombre': actual['delegacion'].nombre,
            'total': porcentaje, 'numero': actual['numero'],
            'ancho': round(porcentaje * 100 / TOPE_ESCALA),
            'previo': redondear(anterior['total']) if anterior else None,
            'ancho_previo': (round(redondear(anterior['total']) * 100 / TOPE_ESCALA)
                             if anterior else None),
            'diferencia': diferencia,
            'texto_diferencia': ('' if diferencia is None
                                 else ('+' if diferencia > 0 else '−' if diferencia < 0 else '')
                                 + f'{abs(diferencia)} pp'),
            'url': _url_panel(periodo, delegacion_id, categoria_id, comparar,
                              delegacion_nueva=pk),
        })
    return filas


def _filas_evidencias(conteos, conteos_previos, periodo, delegacion_id, categoria_id,
                      comparar):
    """Barras por estado registrado; cada una abre el desglose agregado del panel.

    El desglose es agregado y acotado; el vínculo general al Tubo se mantiene
    etiquetado dentro del detalle, sin abrir privilegios nuevos."""
    maximo = max([conteos[clave] for clave in ('aprobadas', 'pendientes', 'rechazadas',
                                               'sin_evidencia')], default=0) or 1
    filas = []
    for estado, nombre, color in ESTADOS:
        clave = SIN_EVIDENCIA if estado is None else estado
        conteo_clave = clave if estado is None else f'{clave}s'
        conteo = conteos[conteo_clave]
        url_detalle = _url_panel(periodo, delegacion_id, categoria_id, comparar,
                                 extras={'estado_detalle': clave},
                                 fragmento=FRAGMENTO_EVIDENCIA)
        filas.append({
            'clave': clave, 'nombre': nombre, 'color': color,
            'cantidad': conteo,
            'previo': (conteos_previos[conteo_clave] if conteos_previos else None),
            'ancho': round(100 * conteo / maximo),
            'url_detalle': url_detalle,
        })
    return filas


def _vinculos_por_delegacion(periodo, delegacion_id, categoria_id, solo_activas=False):
    """Delegación → organizaciones distintas con actividad vinculada, una vez por FK.

    Con ``solo_activas`` el conteo queda dentro del catálogo activo de hoy, de
    modo que los dos segmentos comparten ese mismo denominador; sin él cuenta
    todos los registros vinculados, como en los períodos cerrados."""
    consulta = selectores.en_periodo(
        Actividad.objects.filter(organizacion_id__isnull=False), periodo)
    if delegacion_id is not None:
        consulta = consulta.filter(organizacion__delegacion_id=delegacion_id)
    if categoria_id is not None:
        consulta = consulta.filter(organizacion__categoria_id=categoria_id)
    if solo_activas:
        consulta = consulta.filter(organizacion__activa=True)
    filas = consulta.values('organizacion__delegacion_id').annotate(
        n=Count('organizacion_id', distinct=True))
    return {fila['organizacion__delegacion_id']: fila['n'] for fila in filas}


def _catalogo_por_delegacion(delegacion_id, categoria_id):
    """Catálogo activo de hoy por delegación: el denominador de la cobertura."""
    filtros = {'activa': True}
    if delegacion_id is not None:
        filtros['delegacion_id'] = delegacion_id
    if categoria_id is not None:
        filtros['categoria_id'] = categoria_id
    filas = (OrganizacionComunitaria.objects.filter(**filtros)
             .values('delegacion_id').annotate(n=Count('pk')))
    return {fila['delegacion_id']: fila['n'] for fila in filas}


def _panel_organizaciones(periodo, previo, delegacion_id, categoria_id, comparar):
    """Cobertura por delegación con el catálogo real.

    En el período abierto los dos segmentos y el comparador usan el mismo
    catálogo activo de hoy; el porcentaje no se recorta y queda sin valor si no
    hay organizaciones activas. En un período cerrado se cuentan todos los
    registros vinculados, sin denominador."""
    solo_activas = periodo.abierto
    vinculadas = _vinculos_por_delegacion(periodo, delegacion_id, categoria_id,
                                          solo_activas=solo_activas)
    previas = (_vinculos_por_delegacion(previo, delegacion_id, categoria_id,
                                       solo_activas=solo_activas)
               if previo is not None else {})
    denominador = (_catalogo_por_delegacion(delegacion_id, categoria_id)
                   if solo_activas else None)
    filas = []
    for delegacion in _delegaciones_de_alcance(delegacion_id):
        pk = delegacion.pk
        vinculada = vinculadas.get(pk, 0)
        # Con y sin vínculo comparten el mismo catálogo que la comparación.
        # Un cero real se muestra como cero, nunca como guion.
        previa = previas.get(pk, 0) if previo is not None else None
        total = denominador.get(pk, 0) if denominador is not None else None
        filas.append({
            'pk': pk, 'nombre': delegacion.nombre, 'vinculadas': vinculada,
            'previas': previa, 'total': total,
            'sin_vinculo': max(total - vinculada, 0) if total is not None else None,
            'texto_cobertura': (f'{round(100 * vinculada / total)} %' if total else None),
            'texto_previo_pct': (f'{round(100 * previa / total)} %'
                                 if previo is not None and total else None),
            'url_vinculo': _url_panel(
                periodo, delegacion_id, categoria_id, comparar,
                extras={'org_detalle': 'vinculo', 'org_delegacion': pk},
                fragmento=FRAGMENTO_ORG),
            'url_sin_vinculo': (_url_panel(
                periodo, delegacion_id, categoria_id, comparar,
                extras={'org_detalle': 'sin_vinculo', 'org_delegacion': pk},
                fragmento=FRAGMENTO_ORG) if solo_activas else None),
        })
    return {
        'filas': filas,
        'vinculadas_total': sum(vinculadas.values()),
        'nota': NOTA_ORG_ABIERTO if solo_activas else NOTA_ORG_CERRADO,
    }


def _detalle_organizaciones(parametros, periodo, delegacion_id, categoria_id):
    """Listado acotado del segmento elegido: vinculadas o sin vínculo, dentro del panel."""
    modo = parametros.get('org_detalle', '')
    if modo not in ('vinculo', 'sin_vinculo'):
        return None
    if modo == 'sin_vinculo' and not periodo.abierto:
        return None
    pk = _identificador_acotado(parametros.get('org_delegacion', ''))
    en_alcance = set(_delegaciones_de_alcance(delegacion_id).values_list('pk', flat=True))
    if pk is None or pk not in en_alcance:
        return None
    nombre = Delegacion.objects.filter(pk=pk).values_list('nombre', flat=True).first()
    if modo == 'vinculo':
        consulta = (selectores.en_periodo(
            Actividad.objects.filter(organizacion_id__isnull=False), periodo)
            .filter(organizacion__delegacion_id=pk))
        if categoria_id is not None:
            consulta = consulta.filter(organizacion__categoria_id=categoria_id)
        if periodo.abierto:
            consulta = consulta.filter(organizacion__activa=True)
        base = (consulta.values('organizacion_id', 'organizacion__nombre',
                                'organizacion__categoria__nombre')
                .annotate(vinculadas=Count('pk'))
                .order_by('organizacion__nombre', 'organizacion_id'))
        total = base.count()
        filas = [{'nombre': fila['organizacion__nombre'],
                  'categoria': fila['organizacion__categoria__nombre'] or 'Sin categoría',
                  'vinculadas': fila['vinculadas']}
                 for fila in base[:LIMITE_DETALLE]]
        titulo = f'Organizaciones con vínculo · {nombre}'
        caption = f'Organizaciones con actividad vinculada · {nombre}'
        con_actividades = True
    else:
        vinculados = set(selectores.en_periodo(
            Actividad.objects.filter(organizacion__delegacion_id=pk,
                                     organizacion_id__isnull=False, organizacion__activa=True),
            periodo).values_list('organizacion_id', flat=True))
        consulta = OrganizacionComunitaria.objects.filter(activa=True, delegacion_id=pk)
        if categoria_id is not None:
            consulta = consulta.filter(categoria_id=categoria_id)
        consulta = consulta.exclude(pk__in=vinculados)
        total = consulta.count()
        filas = [{'nombre': n, 'categoria': c or 'Sin categoría', 'vinculadas': None}
                 for n, c in consulta.order_by('nombre', 'pk')
                 .values_list('nombre', 'categoria__nombre')[:LIMITE_DETALLE]]
        titulo = f'Organizaciones sin vínculo · {nombre}'
        caption = f'Catálogo activo sin actividad vinculada · {nombre}'
        con_actividades = False
    nota = (f'Listado real del catálogo para {nombre} en el período elegido. '
            f'Se muestran hasta 25 de {total} organizaciones.')
    return {'titulo': titulo, 'caption': caption, 'filas': filas, 'total': total,
            'con_actividades': con_actividades, 'nota': nota}


def _detalle_evidencia(parametros, periodo, delegacion_id):
    """Desglose agregado del estado elegido: solo conteos, sin registros individuales."""
    estado = parametros.get('estado_detalle', '')
    if estado not in CLAVES_ESTADO:
        return None
    nombre = CLAVES_ESTADO[estado]
    consulta = _actividades_del_periodo(periodo, delegacion_id)
    if estado == SIN_EVIDENCIA:
        consulta = consulta.filter(evidencia__isnull=True)
    else:
        consulta = consulta.filter(evidencia__estado=estado)
    total = consulta.count()
    if delegacion_id is not None:
        grupos = (consulta.values('funcionario__cargo_id', 'funcionario__cargo__nombre')
                  .annotate(n=Count('pk'))
                  .order_by('funcionario__cargo__nombre', 'funcionario__cargo_id'))
        encabezado = 'Cargo'
        filas = [{'nombre': grupo['funcionario__cargo__nombre'] or 'Sin cargo',
                  'cantidad': grupo['n']} for grupo in grupos[:LIMITE_DETALLE]]
    else:
        grupos = (consulta.values('funcionario__delegacion_id',
                                  'funcionario__delegacion__nombre')
                  .annotate(n=Count('pk'))
                  .order_by('funcionario__delegacion__nombre', 'funcionario__delegacion_id'))
        encabezado = 'Delegación'
        filas = [{'nombre': grupo['funcionario__delegacion__nombre'] or 'Sin delegación',
                  'cantidad': grupo['n']} for grupo in grupos[:LIMITE_DETALLE]]
    url_tubo = f"{reverse('agenda:tubo')}?{urlencode({'seccion': 'realizadas', 'estado': estado, 'periodo': periodo.pk})}"
    nota = (f'Desglose agregado por {encabezado.lower()}; no incluye registros '
            f'individuales. Se muestran hasta {LIMITE_DETALLE} filas; '
            f'actividades en este estado: {total}.')
    return {'titulo': f'Actividades {nombre} · {periodo.nombre}',
            'caption': f'Actividades {nombre} por {encabezado.lower()} · {periodo.nombre}',
            'encabezado': encabezado, 'filas': filas, 'total': total,
            'url_tubo': url_tubo, 'nota': nota}


def _panel_personas(periodo, delegacion_id):
    """Detalle de las personas de la delegación elegida, calculado en lote.

    «Sin meta» se muestra aparte: una persona sin asignaciones en el período no
    equivale a 0 % de cumplimiento."""
    personal = list(selectores.personal_activo(delegacion_id).select_related('cargo'))
    con_meta = set(_consultas_con_meta(periodo, personal)) if personal else set()
    estados = {}
    if personal:
        actividades = selectores.en_periodo(
            Actividad.objects.filter(funcionario__in=personal), periodo)
        for fila in (actividades.values('funcionario_id', 'evidencia__estado')
                     .annotate(n=Count('pk'))):
            persona = estados.setdefault(fila['funcionario_id'], {})
            persona['Sin evidencia' if fila['evidencia__estado'] is None
                    else fila['evidencia__estado']] = fila['n']
    filas = selectores.filas_propias(personal, periodo)
    personas = []
    for persona in sorted(personal, key=lambda p: (p.first_name, p.last_name, p.pk)):
        conteos = estados.get(persona.pk, {})
        personas.append({
            'nombre': (persona.first_name + ' ' + persona.last_name).strip(),
            'cargo': persona.cargo.nombre if persona.cargo_id else 'Sin cargo',
            'con_meta': persona.pk in con_meta,
            'total': redondear(total_filas(filas[persona.pk]))
            if persona.pk in con_meta else None,
            'total_registradas': sum(conteos.values()),
            'aprobadas': conteos.get(Evidencia.Estado.APROBADA, 0),
            'pendientes': conteos.get(Evidencia.Estado.PENDIENTE, 0),
            'rechazadas': conteos.get(Evidencia.Estado.RECHAZADA, 0),
            'sin_evidencia': conteos.get('Sin evidencia', 0),
        })
    return personas


def construir_contexto(parametros):
    """Contexto del panel para ``cuentas.views.inicio`` de los roles globales.

    Nunca lanza por un filtro inválido: el parámetro se ignora y el panel vuelve
    a su estado por defecto, de modo que el inicio del rol siempre responde."""
    periodo = periodo_seleccionado(parametros)
    comparar = _comparar_elegido(parametros, periodo)
    previo = _periodo_comparativo(periodo, comparar)
    delegacion_id = _delegacion_elegida(parametros)
    categoria_id = _categoria_elegida(parametros)
    contexto = {
        'hay_periodos': Periodo.objects.exists(),
        'hay_periodo': periodo is not None,
        'periodo': periodo,
        'previo': previo,
        'comparando': previo is not None,
        'comparar': comparar,
        'cerrado': periodo is not None and not periodo.abierto,
        'nota_cumplimiento': NOTA_CUMPLIMIENTO,
        'nota_comparacion': NOTA_COMPARACION,
        'opciones_periodos': _opciones_periodos(periodo),
        'opciones_comparar': _opciones_comparar(periodo, comparar),
        'opciones_delegaciones': _opciones_delegaciones(delegacion_id),
        'opciones_categorias': _opciones_categorias(categoria_id),
        'delegacion_id': delegacion_id,
        'categoria_id': categoria_id,
        # Presentación (T1): «Limpiar» solo con filtros activos del Coordinador;
        # el período elegido explícito también cuenta como filtro activo.
        'filtros_activos': (delegacion_id is not None or categoria_id is not None
                            or bool(comparar)
                            or _identificador_acotado(parametros.get('periodo', '')) is not None),
    }
    if periodo is None:
        return contexto
    personal = selectores.personal_activo(delegacion_id)
    con_meta = set(_consultas_con_meta(periodo, personal))
    personal_total = personal.count()
    conteos = selectores.conteos(_actividades_del_periodo(periodo, delegacion_id))
    conteos_previos = (selectores.conteos(
        _actividades_del_periodo(previo, delegacion_id)) if previo is not None else None)
    contexto.update({
        'conteos': conteos,
        'conteos_previos': conteos_previos,
        # Presentación (T1): la franja del Coordinador muestra la dotación;
        # se reutiliza el mismo conteo que ya usaba «sin meta».
        'funcionarios': personal_total,
        'sin_meta': max(personal_total - len(con_meta), 0),
        'filas_delegaciones': _filas_delegaciones(periodo, previo, delegacion_id,
                                                  categoria_id, comparar),
        'filas_evidencias': _filas_evidencias(conteos, conteos_previos, periodo,
                                              delegacion_id, categoria_id, comparar),
        'organizaciones': _panel_organizaciones(periodo, previo, delegacion_id,
                                                categoria_id, comparar),
        'personas': (_panel_personas(periodo, delegacion_id)
                     if delegacion_id is not None else None),
        'detalle_org': _detalle_organizaciones(parametros, periodo, delegacion_id,
                                               categoria_id),
        'detalle_evidencia': _detalle_evidencia(parametros, periodo, delegacion_id),
    })
    return contexto
