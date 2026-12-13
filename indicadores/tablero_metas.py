"""Tablero de cargos de «Ítems y Metas»: estructura aditiva para cards y drawers.

No define reglas nuevas. Reutiliza el resultado propio de cada funcionario
(``filas_propias``/``total_filas`` con la disponibilidad ya prorrateada), el redondeo y
el nivel del sistema (``redondear``/``nivel``), el promedio de cargos (``promedio``), la
plantilla del cargo y el ajuste personal por felicitaciones y reclamos
(``ajuste_de_conteos``). Aquí solo se agrupa y se presenta.

Las lecturas se hacen por colección —personas, asignaciones vigentes del período,
plantilla, ítems y conteos—, nunca una por cargo ni una por ítem: ``items_del_grupo`` se
equivale con una consulta agregada por cargo y ``leer_asignaciones`` con una agregada por
persona. ``personalizada`` compara la asignación vigente con la meta del ítem activo del
cargo, igual que la lectura individual de ``views.py``.
"""
from collections import defaultdict

from django.db.models import Count, F, Sum

from actividades.selectores import funcionarios_asignables
from agenda.cumplimiento import nivel as _nivel


def _nivel_semaforo(porcentaje):
    """Semáforo visual del tablero: rojo < 50, ámbar 50-79, esmeralda >= 80."""
    valor = _redondear(porcentaje)
    return 'verde' if valor >= 80 else 'ambar' if valor >= 50 else 'rojo'
from agenda.cumplimiento import promedio as _promedio
from agenda.cumplimiento import redondear as _redondear
from agenda.cumplimiento import total_filas as _total_filas
from agenda.reconocimientos_selectores import ajuste_de_conteos, conteos_por_grupo
from agenda.selectores import filas_propias
from organizacion.models import Cargo
from organizacion.personas import normalizar_busqueda

from .asignaciones import _alcance
from .models import AsignacionMetaFuncionario, Item, MetaItem

CIEN = 100
SIN_CONTEOS = {'felicitaciones': 0, 'reclamos': 0}


def iniciales(persona):
    """Iniciales del avatar de la card; solo presentación."""
    letras = ''.join(parte[:1] for parte in (persona.first_name, persona.last_name) if parte)
    if letras:
        return letras.upper()
    return (persona.email or '?')[:1].upper()


def _resumen_asignaciones(personas, periodo):
    """Ítems y ponderación propios por funcionario, en una sola consulta agregada.

    Solo cuentan las filas vigentes: el ítem debe seguir perteneciendo al cargo y la
    delegación actuales del funcionario, igual que la lectura individual.
    """
    if periodo is None or not personas:
        return {}
    filas = (AsignacionMetaFuncionario.objects
             .filter(periodo=periodo, funcionario__in=personas,
                     item__cargo_id=F('funcionario__cargo_id'),
                     item__delegacion_id=F('funcionario__delegacion_id'))
             .values('funcionario_id')
             .annotate(metas=Count('id'), ponderacion=Sum('peso')))
    return {fila['funcionario_id']: fila for fila in filas}


def _personalizadas(personas, periodo, delegacion):
    """Funcionarios cuya asignación vigente difiere de la plantilla de su cargo.

    Es la misma comparación que la lectura individual: solo se marcan los ítems activos
    que tienen meta de cargo y cuyos valores propios no coinciden con ella.
    """
    if periodo is None or not personas:
        return set()
    plantilla = {meta.item_id: (meta.peso, meta.objetivo) for meta in MetaItem.objects.filter(
        periodo=periodo, item__delegacion=delegacion, item__activo=True).only(
            'item_id', 'peso', 'objetivo')}
    propias = (AsignacionMetaFuncionario.objects
               .filter(periodo=periodo, funcionario__in=personas, item__activo=True,
                       item__cargo_id=F('funcionario__cargo_id'),
                       item__delegacion_id=F('funcionario__delegacion_id'))
               .values_list('funcionario_id', 'item_id', 'peso', 'objetivo'))
    ajustadas = set()
    for funcionario_id, item_id, peso, objetivo in propias:
        base = plantilla.get(item_id)
        if base is not None and base != (peso, objetivo):
            ajustadas.add(funcionario_id)
    return ajustadas


def _items_por_cargo(delegacion):
    """Cantidad de ítems del cargo en la delegación, en una consulta."""
    filas = (Item.objects.filter(delegacion=delegacion).values('cargo_id')
             .annotate(n=Count('id')))
    return {fila['cargo_id']: fila['n'] for fila in filas}


def _ponderacion_por_cargo(delegacion, periodo):
    """Ponderación de la plantilla de cada cargo, en una consulta."""
    if periodo is None:
        return {}
    filas = (MetaItem.objects.filter(periodo=periodo, item__delegacion=delegacion)
             .values('item__cargo_id').annotate(peso=Sum('peso')))
    return {fila['item__cargo_id']: fila['peso'] or 0 for fila in filas}


def _fila(persona, propias, conteos, resumen, ajustadas):
    """Fila de la card: resultado propio, ajuste personal y estado de la ponderación."""
    puntaje = _total_filas(propias.get(persona.pk, []))
    base = _redondear(puntaje)
    conteo = conteos.get((persona.pk, persona.delegacion_id), SIN_CONTEOS)
    ajuste = ajuste_de_conteos(base, conteo)
    propio = resumen.get(persona.pk, {})
    return {
        'persona': persona,
        'iniciales': iniciales(persona),
        'metas': propio.get('metas', 0),
        'base': base,
        'final': _redondear(ajuste['puntaje']),
        'delta': _redondear(ajuste['delta']),
        'personalizada': persona.pk in ajustadas,
        'ponderacion': propio.get('ponderacion', 0) or 0,
        'nivel': _nivel_semaforo(ajuste['puntaje']),
        'avance_pct': max(0, min(base, CIEN)),
    }


def construir_tablero(delegacion, periodo, seleccionado=None, busqueda=''):
    """Tablero de cargos con sus funcionarios y el resumen global.

    ``seleccionado`` solo agrega la navegación «anterior/siguiente» del drawer de
    funcionario; ``busqueda`` filtra las filas igual que la búsqueda por nombre de la
    vista, conservando a la persona elegida para que su drawer siga navegable.
    """
    vacio = {'cumplimiento': 0, 'nivel': 'sin-datos', 'cargos_activos': 0,
             'funcionarios_con_meta': 0, 'cargos': [], 'seleccion': None}
    if delegacion is None:
        return vacio
    personas = list(funcionarios_asignables(_alcance(delegacion)))
    palabras = normalizar_busqueda(busqueda).split() if busqueda else []
    if palabras:
        personas = [p for p in personas
                    if all(t in normalizar_busqueda(p.get_full_name()) for t in palabras)]
        if seleccionado is not None and seleccionado.pk not in {p.pk for p in personas}:
            personas.append(seleccionado)
    cargos_activos = list(Cargo.objects.filter(activo=True).order_by('nombre'))
    nombres = {cargo.pk: cargo.nombre for cargo in cargos_activos}
    # El cargo se ordena por nombre y, dentro de él, por nombre completo.
    personas.sort(key=lambda p: (nombres.get(p.cargo_id, ''), p.get_full_name().lower(), p.pk))
    conteo_items = _items_por_cargo(delegacion)
    ponderacion = _ponderacion_por_cargo(delegacion, periodo)
    propias = filas_propias(personas, periodo) if personas and periodo is not None else {}
    conteos = (conteos_por_grupo([(p.pk, p.delegacion_id) for p in personas], periodo)
               if personas and periodo is not None else {})
    resumen = _resumen_asignaciones(personas, periodo)
    ajustadas = _personalizadas(personas, periodo, delegacion)
    filas = defaultdict(list)
    for persona in personas:
        if persona.cargo_id is not None:
            filas[persona.cargo_id].append(
                _fila(persona, propias, conteos, resumen, ajustadas))

    cargos, promedios, con_meta = [], [], 0
    for cargo in cargos_activos:
        filas_cargo = filas.get(cargo.pk, [])
        if not filas_cargo and not conteo_items.get(cargo.pk):
            continue        # un cargo sin funcionarios ni ítems no aporta nada al tablero
        asignadas = [fila for fila in filas_cargo if fila['metas']]
        cumplimiento = _redondear(_promedio([f['final'] for f in asignadas])) if asignadas else 0
        if asignadas:
            promedios.append(cumplimiento)
            con_meta += len(asignadas)
        cargos.append({
            'cargo': cargo,
            'funcionarios_total': len(filas_cargo),
            'items': conteo_items.get(cargo.pk, 0),
            'ponderacion': ponderacion.get(cargo.pk, 0),
            'cumplimiento': cumplimiento,
            'nivel': _nivel_semaforo(cumplimiento),
            'filas': filas_cargo,
        })

    seleccion = None
    if seleccionado is not None:
        for cargo in cargos:
            claves = [fila['persona'].pk for fila in cargo['filas']]
            if seleccionado.pk in claves:
                posicion = claves.index(seleccionado.pk)
                seleccion = {
                    'cargo': cargo['cargo'],
                    'posicion': posicion + 1,
                    'total': len(claves),
                    'fila': cargo['filas'][posicion],
                    'anterior': (cargo['filas'][posicion - 1]['persona']
                                 if posicion > 0 else None),
                    'siguiente': (cargo['filas'][posicion + 1]['persona']
                                  if posicion + 1 < len(claves) else None),
                }
                break
    cumplimiento = _redondear(_promedio(promedios))
    return {
        'cumplimiento': cumplimiento,
        'nivel': _nivel_semaforo(cumplimiento),
        'cargos_activos': len(cargos),
        'funcionarios_con_meta': con_meta,
        'cargos': cargos,
        'seleccion': seleccion,
    }
