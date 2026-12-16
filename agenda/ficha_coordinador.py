"""Selector canónico de la Ficha resumen del funcionario para el Coordinador (T1).

Solo lectura: no escribe ni cambia permisos. Compone exactamente los mismos servicios
del sistema (``agenda.selectores.perfil``, la aritmética de ausencias de
``agenda.selectores``, los mismos totales y promedio por cargo que ``resumen_global``,
y el alcance de felicitaciones y reclamos) para que la ficha no calcule nada
por su cuenta y no haya desfases numéricos con el resto de la agenda.

El contrato del payload lo fijan las pruebas públicas de
``agenda.tests.test_ficha_coordinador``; la vista (``agenda.views.ficha_coordinador``)
llama a ``ficha(persona, periodo)`` a través del módulo para que la salida pueda
parchearse en las pruebas de presentación (T2).
"""
from django.db.models import Exists, OuterRef

from cuentas.models import Ausencia
from indicadores.asignaciones import asignaciones_de
from organizacion.felicitaciones_reclamos import registros_puntuables, registros_visibles

from . import selectores
from .cumplimiento import promedio, total_filas


def filas_meta_de(persona, periodo, filas):
    """Filas de la pauta propia: la fila calculada, la meta base y la ajustada.

    La meta base es la de la asignación personal (``AsignacionMetaFuncionario``), nunca
    la plantilla del cargo (``MetaItem``); la ajustada es la meta ya prorrateada por
    ausencias que trae la propia fila de ``calcular_filas``.
    """
    propias = {asignacion.item_id: asignacion for asignacion in asignaciones_de(persona, periodo)}
    return [{'fila': fila, 'meta_base': propias[fila.item.pk].objetivo, 'ajustada': fila.meta}
            for fila in filas]


def ausencias_de(persona_id, periodo):
    """Ausencias del período y sus días hábiles, más el total sin duplicados.

    Cada entrada expone el motivo crudo, el rango completo registrado (inicio y fin)
    y los días hábiles recortados al período con el mismo cálculo exacto que usa el
    prorrateo de metas. ``periodo=None`` no lista ninguna fecha fuera de período.
    """
    habiles = selectores.habiles_del_periodo(periodo)
    if periodo is None:
        return [], 0
    entradas, descontados = [], set()
    filas = Ausencia.objects.filter(funcionario_id=persona_id, fecha_inicio__lte=periodo.fecha_fin)
    for ausencia in filas.order_by('fecha_inicio', 'pk'):
        coincidencias = selectores.habiles_de_ausencia(
            ausencia.fecha_inicio, ausencia.dias, habiles, periodo)
        if ausencia.fecha_fin < periodo.fecha_inicio:
            continue
        entradas.append({'tipo': ausencia.motivo, 'inicio': ausencia.fecha_inicio,
                         'fin': ausencia.fecha_fin, 'dias_habiles': len(coincidencias)})
        descontados.update(coincidencias)
    return entradas, len(descontados)


def registros_de(actor, persona, periodo):
    """Últimos registros visibles del período, incluso los históricos que no puntúan."""
    if periodo is None:
        return []
    puntuables = registros_puntuables(periodo).filter(pk=OuterRef('pk'))
    registros = (registros_visibles(actor).filter(
        funcionario=persona, delegacion_id=persona.delegacion_id,
        fecha__range=(periodo.fecha_inicio, periodo.fecha_fin),
    ).select_related(None).only('tipo', 'fecha', 'asunto')
        .annotate(puntua=Exists(puntuables)).order_by('-fecha', '-pk')[:5])
    return [{'fecha': registro.fecha, 'get_tipo_display': registro.get_tipo_display(),
             'asunto': registro.asunto, 'puntua': registro.puntua} for registro in registros]


def cumplimiento_cargo_de(persona, periodo):
    """Cumplimiento del cargo: el promedio canónico de los resultados individuales.

    Es exactamente el total del grupo (delegación, cargo) de ``resumen_global``, el
    mismo que publica el detalle de delegación; nunca el avance compartido de un
    compañero. Sin período o sin cargo no hay referencia que mostrar.
    """
    if periodo is None or persona.cargo_id is None:
        return None
    equipo = list(selectores.personal_activo(persona.delegacion_id).filter(cargo_id=persona.cargo_id))
    if not equipo:
        return None
    propias = selectores.filas_propias(equipo, periodo)
    return promedio(total_filas(filas) for filas in propias.values())


def motivos_ausencia():
    """Etiquetas de los motivos de ausencia para la presentación (T2 mapea el tipo crudo)."""
    return dict(Ausencia.Motivo.choices)


def ficha(persona, periodo, *, actor, ver_ausencias=True, ver_registros=True):
    """Payload canónico de la ficha resumen (T1, S1–S6); sin aritmética propia."""
    datos = selectores.perfil(persona, periodo)
    ausencias, dias_ausencia = ausencias_de(persona.pk, periodo) if ver_ausencias else ([], 0)
    metas = filas_meta_de(persona, periodo, datos['filas'])
    return {
        **datos,
        'delegacion': persona.delegacion,
        'filas_meta': metas,
        'cumplimiento_cargo': cumplimiento_cargo_de(persona, periodo),
        'ausencias_periodo': ausencias,
        'dias_ausencia': dias_ausencia,
        'ajuste_metas': dias_ausencia > 0 and bool(metas),
        'registros_reconocimiento': registros_de(actor, persona, periodo) if ver_registros else [],
        'ver_ausencias': ver_ausencias,
        'ver_registros': ver_registros,
        'motivos_ausencia': motivos_ausencia(),
    }
