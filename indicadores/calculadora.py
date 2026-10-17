"""Calculadora de cumplimiento: porcentaje de avance de un funcionario en un período."""

from datetime import date
from .models import MetaItem


def porcentaje_esperado(periodo, hoy=None):
    # Cuánto del período ya pasó, en %. Es la meta contra la que se compara el semáforo.
    hoy = hoy or date.today()
    transcurridos = (hoy - periodo.fecha_inicio).days + 1
    transcurridos = max(0, min(transcurridos, periodo.dias))
    return transcurridos / periodo.dias * 100


def cumplimiento_item(funcionario, meta):
    # Cumplimiento de UN ítem: actividades aprobadas ÷ objetivo (tope 100 %) × peso.
    from actividades.models import Actividad

    hechas = Actividad.aprobadas_de(funcionario, meta.item, meta.periodo).count()
    porcentaje = min(hechas / meta.objetivo * 100, 100)
    aporte = porcentaje * meta.peso / 100
    return {
        'item': meta.item,
        'hechas': hechas,
        'objetivo': meta.objetivo,
        'peso': meta.peso,
        'porcentaje': porcentaje,
        'aporte': aporte,
    }


def cumplimiento_funcionario(funcionario, periodo):
    # Suma los aportes de todas las metas del funcionario en el período.
    metas = MetaItem.objects.filter(
        periodo=periodo,
        item__cargo=funcionario.cargo,
        item__delegacion=funcionario.delegacion,
        item__activo=True,
    )
    detalle = [cumplimiento_item(funcionario, meta) for meta in metas]
    total = sum(fila['aporte'] for fila in detalle)
    return {'total': total, 'detalle': detalle}


def semaforo(cumplimiento, esperado):
    # Devuelve el color según qué tan cerca está el cumplimiento de lo esperado.
    if cumplimiento >= esperado:
        return 'verde'
    if cumplimiento >= esperado - 15:
        return 'amarillo'
    return 'rojo'


def resumen_funcionario(funcionario, periodo, hoy=None):
    # Junta todo: cumplimiento real, lo esperado y el color. Es lo que usan las vistas.
    resultado = cumplimiento_funcionario(funcionario, periodo)
    esperado = porcentaje_esperado(periodo, hoy)
    return {
        'total': resultado['total'],
        'detalle': resultado['detalle'],
        'esperado': esperado,
        'semaforo': semaforo(resultado['total'], esperado),
    }
