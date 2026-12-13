"""Lecturas y aritmética de presentación; no son puntaje oficial ni historia de estados."""
from collections import Counter, defaultdict
from datetime import date
from itertools import accumulate

from django.db.models import Count, Exists, OuterRef
from django.utils import timezone

from actividades.models import Actividad
from actividades.selectores_revision import bandeja_revision
from indicadores.asignaciones import asignaciones_de
from indicadores.models import AsignacionMetaFuncionario

from .selectores import en_periodo


def habiles(inicio, fin):
    semanas, resto = divmod(max(0, (fin - inicio).days + 1), 7)
    return semanas * 5 + sum((inicio.weekday() + n) % 7 < 5 for n in range(resto))


def calendario(periodo):
    hoy = timezone.localdate()
    if not periodo:
        return None, 'sin_periodo', None, None, None
    inicio, fin = periodo.fecha_inicio, periodo.fecha_fin
    corte = min(hoy, fin)
    total = habiles(inicio, fin)
    if hoy < inicio:
        return corte, 'futuro', total, None, total
    estado = ('reconstruccion' if hoy > fin else 'en_curso' if periodo.abierto else 'cerrado')
    transcurridos = habiles(inicio, corte)
    return corte, estado, total, transcurridos if total else None, total - transcurridos


def lecturas(delegado, periodo, propias, corte, revisar):
    """Un lote de objetivos originales y un agregado canónico de créditos por par/fecha."""
    alcance = AsignacionMetaFuncionario.objects.none()
    for persona, filas in propias.items():
        if filas:
            alcance |= asignaciones_de(persona, periodo).filter(item_id__in=[fila.item.pk for fila in filas])
    originales = {(persona, item): objetivo for persona, item, objetivo in
                  alcance.order_by().values_list('funcionario_id', 'item_id', 'objetivo')}
    creditos = defaultdict(Counter)
    pendientes = Counter() if revisar else None
    if originales:
        par = Exists(alcance.filter(funcionario_id=OuterRef('funcionario_id'), item_id=OuterRef('item_id')))
        if corte >= periodo.fecha_inicio:
            base = en_periodo(Actividad.objects.filter(par, fecha__lte=corte), periodo)
            grupos = (Actividad.puntuables(base).order_by()
                      .values_list('funcionario_id', 'item_id', 'fecha').annotate(n=Count('pk')))
            for persona, item, fecha, n in grupos:
                creditos[persona, item][fecha] = n
        if revisar:
            grupos = (en_periodo(bandeja_revision(delegado, 'evidencia').filter(par), periodo).order_by()
                      .values_list('funcionario_id', 'item_id').annotate(n=Count('pk')))
            pendientes.update({(persona, item): n for persona, item, n in grupos})
    return originales, creditos, pendientes


def resumen(filas, ritmo, revisar):
    """Suma comparaciones por asignación; el excedente nunca cubre otra fila."""
    total = {campo: sum(fila[campo] for fila in filas)
             for campo in ('meta', 'meta_original', 'avance', 'falta', 'cubierto')}
    total.update(asignaciones=len(filas),
                 referencia=sum(f['referencia'] for f in filas) if ritmo else None,
                 brecha=sum(f['brecha'] for f in filas) if ritmo else None,
                 bajo_ritmo=sum(f['brecha'] > 0 for f in filas) if ritmo else None,
                 pendientes=sum(f['pendientes'] for f in filas) if revisar else None)
    # Porcentajes enteros; pendientes es ancho adicional, no un total acumulado.
    meta = total['meta']
    if meta:
        pct = 100 * total['avance'] // meta
        total['pct'] = pct
        total['nivel'] = 'rojo' if pct < 50 else 'ambar' if pct < 80 else 'verde'
        total['extra'] = max(0, pct - 100)
    else:
        total['pct'] = None
        total['nivel'] = ''
        total['extra'] = None
    total['barra'] = {
        'acreditadas': 100 * total['cubierto'] // meta,
        'pendientes': 100 * sum(min(f['pendientes'], f['falta']) for f in filas) // meta if revisar else None,
        'referencia': 100 * total['referencia'] // meta,
    } if meta and ritmo else None
    return total


def grafico(periodo, corte, filas, creditos, referencia, total_habiles):
    """Dominio completo del período, escala compartida y SVG acotado por columnas."""
    if not filas or corte < periodo.fecha_inicio:
        return None
    inicio, fin = periodo.fecha_inicio, periodo.fecha_fin
    ancho, alto = 400, 100
    dias = (fin - inicio).days

    def x(fecha):
        return ancho * (fecha - inicio).days // dias if dias else ancho

    por_fecha = Counter()
    for fila in filas:
        por_fecha.update(creditos[fila['persona'].pk, fila['item'].pk])
    fechas = sorted(por_fecha.items())
    tabla = [(fecha, n, total) for (fecha, n), total in zip(fechas, accumulate(n for _, n in fechas))]
    maximo = max(1, sum(por_fecha.values()), referencia or 0)

    def trazo(puntos):
        pasos = dict(puntos)  # última observación en columnas SVG compartidas
        return ' '.join(['M 0 100', *(f'H {xx} V {alto - alto * n // maximo}' for xx, n in pasos.items())])

    ref = None
    if referencia is not None:
        objetivos = Counter(fila['meta'] for fila in filas)
        puntos = {}
        primero, ultimo = inicio.toordinal(), corte.toordinal()
        for xx in range(x(corte) + 1):
            # Último día hábil en esta columna, si alguna fecha corresponde a ella.
            ordinal = min(ultimo, primero + ((xx + 1) * dias - 1) // ancho) if dias else primero
            if ordinal < primero:
                continue
            ordinal -= max(0, date.fromordinal(ordinal).weekday() - 4)
            if ordinal >= primero and x(fecha := date.fromordinal(ordinal)) == xx:
                dias_ref = habiles(inicio, fecha)
                puntos[xx] = sum(n * (meta * dias_ref // total_habiles) for meta, n in objetivos.items())
        ref = trazo(puntos.items())
        if not puntos or next(reversed(puntos)) != x(corte):
            ref += f' H {x(corte)}'

    return {'filas': tabla, 'trazo': trazo((x(fecha), total) for fecha, _, total in tabla)
            if tabla else f'M 0 100 H {x(corte)}', 'trazo_referencia': ref,
            'inicio': inicio, 'fin': fin, 'corte': corte, 'x_corte': x(corte),
            'ancho': ancho, 'alto': alto, 'maximo': maximo}
