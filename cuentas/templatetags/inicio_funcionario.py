"""Filtros de presentación para el Inicio del Funcionario (T2, S1/S3)."""
from django import template

register = template.Library()


@register.filter
def puntos_cupo(cupo):
    """Puntos de uso del cupo canónico: True por cada registro ya utilizado."""
    try:
        limite = max(0, int(cupo.get('limite', 0)))
        usados = min(limite, max(0, int(cupo.get('usados', 0))))
    except (AttributeError, TypeError, ValueError):
        return []
    return [indice < usados for indice in range(limite)]
