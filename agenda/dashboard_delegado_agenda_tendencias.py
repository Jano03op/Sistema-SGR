"""Tendencias de la pestaña Agenda: flujo semanal, estado y decisiones (T1, S2–S4).

Solo lectura, con dos cohortes distintos por diseño:
- Flujo semanal: eventos por su propia fecha (creadas por la fecha local de
  ``creada_en``; cerradas por la fecha de la actividad vinculada), recortado a
  ``min(fecha_fin, hoy)``. No es un inventario del pendiente histórico: es la
  serie de entradas y cierres observada por semana.
- Compromisos del período: ``compromisos_de`` sin ``RETIRADO`` con
  ``fecha_limite`` dentro del período seleccionado, la misma base de plazos de
  los KPI de Agenda. Sin filtro por fecha de creación ni recorte al hoy: una
  tarea creada antes del período pero con plazo en él pertenece aquí.

Contrato de ``contexto['agenda']['tendencias']``:
- ``semanal``:
  - ``semanas``: lista de ``{'inicio': lunes, 'creadas': int, 'cerradas': int}``
    desde el lunes del ``fecha_inicio`` del período hasta el lunes de
    ``min(fecha_fin, hoy)``; solo se incluyen semanas con al menos un día
    observable (sin puntos cero futuros, ni siquiera si el inicio pedido cae en
    la misma semana del recorte) y la primera/última pueden ser parciales.
  - ``creadas``/``cerradas``: un punto por semana con geometría estable para
    SVG: ``{'x': 0..1, 'y': 0..1, 'cx', 'cy': píxeles, 'valor': int,
    'semana': lunes, 'etiqueta': texto de tooltip}``. Ejes: x = semanas de
    izquierda a derecha, y = conteo con el origen abajo a la izquierda; ``y``
    es proporcional a ``maximo``.
  - ``eje_x``: a lo sumo 5 marcas ``{'x': 0..1, 'cx': píxel, 'etiqueta': 'd/m'}``.
  - ``grafico``: lienzo listo para T2: ``ancho``/``alto`` del viewBox,
    ``pad_x``/``pad_y``, ``leyenda`` (``creadas``/``cerradas``) y las polilíneas
    ``linea_creadas``/``linea_cerradas`` armadas de las mismas observaciones
    (``"cx,cy cx,cy …"``; vacías sin semanas).
  - ``hasta``: recorte ``min(fecha_fin, hoy)``; ``maximo``: tope de ``y``.
  - ``total_creadas``/``total_cerradas``/``neto``: totales observados.
  - ``resumen``: línea automática (neto observado, sin afirmar crecimiento del
    pendiente); ``nota``: advertencia de alcance.
- ``trabajo``: barra apilada de ``fila_barra`` (subtítulo «Compromisos del
  período por fecha límite.») con ``nota`` (Por verificar se cuenta dentro de
  En proceso).
- ``decisiones``: barra apilada de ``fila_barra`` (subtítulo «Realizados del
  período por fecha límite.») con ``nota`` y ``espera``:
  ``{'mediana': días|None, 'maximo': int|None, 'desconocidos': int,
  'pendientes': int}`` solo para el período vigente (``None`` en históricos).
  La corrección activa (solicitada/enviada) precede al puntaje; ``Aprobado``
  exige ``puntuar`` verdadero sin confirmación pendiente, ``Rechazado`` un no
  explícito, y el resto cae en ``Por decidir`` (incluye el sí histórico sin
  confirmación requerida). La evidencia aprobada no es una decisión. La edad
  pendiente arranca en la aprobación documentada de la evidencia y la de
  corrección en su solicitud; los casos sin fecha fiable quedan contados en
  ``desconocidos`` con total retenido.
"""
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from django.db.models import BooleanField, Case, Count, Value, When
from django.db.models.functions import TruncDate, TruncWeek

from actividades.models import Actividad, CorreccionActividad, Evidencia
from actividades.selectores_revision import revision_historica_pendiente

from .dashboard_delegado_agenda import ESTADO, dias_espera, fila_barra, mediana
from .selectores import compromisos_de


COLUMNAS_TRABAJO = (('control', 'Ingresado'), ('warn', 'Pendiente'),
                    ('info', 'En proceso'), ('ok', 'Realizado'))
COLUMNAS_DECISION = (('ok', 'Aprobado'), ('warn', 'A corregir'),
                     ('bad', 'Rechazado'), ('control', 'Por decidir'))
MARCAS_EJE = 5
ANCHO, ALTO, PAD_X, PAD_Y = 480, 200, 28, 20
NOTA_FLUJO = 'Entradas y cierres observados por semana; no es un inventario del pendiente histórico.'
NOTA_TRABAJO = 'Por verificar se cuenta dentro de En proceso.'
NOTA_DECISION = 'La evidencia aprobada no es una decisión: solo el puntaje explícito cuenta.'


def lunes(fecha):
    return fecha - timedelta(days=fecha.weekday())


def fraccion(i, total):
    return round(i / (total - 1), 4) if total > 1 else 0.5


def posicion(x, y):
    """Píxel del punto en el lienzo ``ANCHO×ALTO`` con su relleno; ejes en el docstring."""
    return (round(PAD_X + x * (ANCHO - 2 * PAD_X), 1),
            round(ALTO - PAD_Y - y * (ALTO - 2 * PAD_Y), 1))


def cohort_flujo(delegado, periodo, hasta):
    """Cohorte del flujo semanal: compromisos creados en la ventana observable."""
    return (compromisos_de(delegado).exclude(estado=ESTADO.RETIRADO).order_by()
            .annotate(creada=TruncDate('creada_en'))
            .filter(creada__gte=periodo.fecha_inicio, creada__lte=hasta))


def cohort_periodo(delegado, periodo):
    """Compromisos del período por fecha límite: la base de plazos de los KPI de Agenda."""
    return (compromisos_de(delegado).exclude(estado=ESTADO.RETIRADO).order_by()
            .filter(fecha_limite__range=(periodo.fecha_inicio, periodo.fecha_fin)))


def a_fecha(valor):
    return valor.date() if isinstance(valor, datetime) else valor


def conteo_semanal(queryset, campo):
    filas = queryset.annotate(semana=TruncWeek(campo)).values('semana').annotate(n=Count('pk'))
    return {a_fecha(fila['semana']): fila['n'] for fila in filas}


def datos_semanales(delegado, periodo, hasta):
    semanas = []
    actual, final = lunes(periodo.fecha_inicio), lunes(hasta)
    while actual <= final:
        # Solo semanas con al menos un día observable: nunca un punto cero futuro,
        # aunque el inicio pedido comparta semana calendario con el recorte.
        if max(actual, periodo.fecha_inicio) <= min(actual + timedelta(days=6), hasta):
            semanas.append({'inicio': actual, 'creadas': 0, 'cerradas': 0})
        actual += timedelta(days=7)
    if semanas:
        creadas = conteo_semanal(cohort_flujo(delegado, periodo, hasta), 'creada_en')
        cerradas = conteo_semanal(
            compromisos_de(delegado).exclude(estado=ESTADO.RETIRADO).order_by().filter(
                estado=ESTADO.REALIZADO, actividad__fecha__isnull=False,
                actividad__fecha__gte=periodo.fecha_inicio, actividad__fecha__lte=hasta),
            'actividad__fecha')
        for semana in semanas:
            semana['creadas'] = creadas.get(semana['inicio'], 0)
            semana['cerradas'] = cerradas.get(semana['inicio'], 0)
    total_creadas = sum(s['creadas'] for s in semanas)
    total_cerradas = sum(s['cerradas'] for s in semanas)
    maximo = max((s[clave] for s in semanas for clave in ('creadas', 'cerradas')), default=0)
    total = len(semanas)
    puntos, lineas = {}, {}
    for clave, verbo in (('creadas', 'creadas'), ('cerradas', 'cerradas')):
        serie = []
        for i, semana in enumerate(semanas):
            x, y = fraccion(i, total), round(semana[clave] / maximo, 4) if maximo else 0.0
            cx, cy = posicion(x, y)
            serie.append({'x': x, 'y': y, 'cx': cx, 'cy': cy, 'valor': semana[clave],
                          'semana': semana['inicio'],
                          'etiqueta': f'Semana del {semana["inicio"].day}/{semana["inicio"].month}: '
                                      f'{semana[clave]} {verbo}'})
        puntos[clave] = serie
        lineas[clave] = ' '.join(f'{p["cx"]:g},{p["cy"]:g}' for p in serie)
    marcas = range(total) if total <= MARCAS_EJE else sorted(
        {round(i * (total - 1) / (MARCAS_EJE - 1)) for i in range(MARCAS_EJE)})
    eje_x = []
    for i in marcas:
        x = fraccion(i, total)
        eje_x.append({'x': x, 'cx': posicion(x, 0)[0],
                      'etiqueta': f'{semanas[i]["inicio"].day}/{semanas[i]["inicio"].month}'})
    grafico = {'ancho': ANCHO, 'alto': ALTO, 'pad_x': PAD_X, 'pad_y': PAD_Y,
               'leyenda': {'creadas': 'Creadas', 'cerradas': 'Cerradas'},
               'linea_creadas': lineas['creadas'], 'linea_cerradas': lineas['cerradas']}
    neto = total_creadas - total_cerradas
    sobre = sum(1 for s in semanas if s['creadas'] > s['cerradas'])
    if total:
        resumen = f'Creadas > cerradas en {sobre} de {total} semanas: neto {neto:+d}.'
    else:
        resumen = 'Sin semanas en el período seleccionado.'
    return {'semanas': semanas, **puntos, 'eje_x': eje_x, 'grafico': grafico, 'hasta': hasta,
            'maximo': maximo, 'total_creadas': total_creadas, 'total_cerradas': total_cerradas,
            'neto': neto, 'resumen': resumen, 'nota': NOTA_FLUJO}


def datos_trabajo(cohort):
    conteos = dict(cohort.values('estado').annotate(n=Count('pk')).values_list('estado', 'n'))
    barra = fila_barra(COLUMNAS_TRABAJO, 'Estado de trabajo',
                       'Compromisos del período por fecha límite.', [
        conteos.get(ESTADO.INGRESADO, 0), conteos.get(ESTADO.PENDIENTE, 0),
        conteos.get(ESTADO.EN_PROCESO, 0) + conteos.get(ESTADO.POR_VERIFICAR, 0),
        conteos.get(ESTADO.REALIZADO, 0)])
    barra['nota'] = NOTA_TRABAJO
    return barra


def datos_decisiones(pks, hoy, vigente):
    activas = {fila['actividad_id']: fila['solicitada_en'] for fila in CorreccionActividad.objects.filter(
        actividad_id__in=pks, estado__in=('solicitada', 'enviada')).values('actividad_id', 'solicitada_en')}
    historica = Case(When(revision_historica_pendiente(), then=Value(True)),
                     default=Value(False), output_field=BooleanField())
    filas = (Actividad.objects.filter(pk__in=pks).order_by().annotate(historica=historica)
             .values_list('pk', 'puntuar', 'historica', 'evidencia__estado', 'evidencia__validada_en'))
    conteos, mediciones, desconocidos = Counter(), defaultdict(list), Counter()
    for pk, puntuar, sin_confirmar, estado_evidencia, aprobada_en in filas.iterator():
        # La edad pendiente solo arranca en una aprobación documentada: la fecha de
        # una validación rechazada no es el inicio de la espera por puntaje.
        if estado_evidencia != Evidencia.Estado.APROBADA:
            aprobada_en = None
        if pk in activas:
            clave, entrada = 'a_corregir', activas[pk]
        elif puntuar is False:
            clave, entrada = 'rechazado', None
        elif puntuar is True and not sin_confirmar:
            clave, entrada = 'aprobado', None
        else:
            clave, entrada = 'por_decidir', aprobada_en
        conteos[clave] += 1
        dias = dias_espera(entrada, hoy)
        if dias is None:
            desconocidos[clave] += 1
        else:
            mediciones[clave].append(dias)
    espera = {'mediana': mediana(mediciones['a_corregir'] + mediciones['por_decidir']),
              'maximo': max(mediciones['a_corregir'] + mediciones['por_decidir'], default=None),
              'desconocidos': desconocidos['a_corregir'] + desconocidos['por_decidir'],
              'pendientes': conteos['a_corregir'] + conteos['por_decidir']} if vigente else None
    barra = fila_barra(COLUMNAS_DECISION, 'Decisión sobre los realizados',
                       'Realizados del período por fecha límite.',
                       [conteos['aprobado'], conteos['a_corregir'], conteos['rechazado'],
                        conteos['por_decidir']])
    barra['nota'] = NOTA_DECISION
    barra['espera'] = espera
    return barra


def datos_tendencias(delegado, periodo, hoy, vigente):
    hasta = min(periodo.fecha_fin, hoy)
    plazo = cohort_periodo(delegado, periodo)
    realizados = list(plazo.filter(estado=ESTADO.REALIZADO).values_list('actividad_id', flat=True))
    return {'semanal': datos_semanales(delegado, periodo, hasta),
            'trabajo': datos_trabajo(plazo),
            'decisiones': datos_decisiones(realizados, hoy, vigente)}
