"""Ficha resumen del Coordinador (T2, S2–S6): presentación de lecturas canónicas.

Solo traduce datos ya calculados por el selector del backend (T1): etiqueta el
motivo de una ausencia con el catálogo del modelo cuando el contexto no trae el
diccionario ``motivos_ausencia``, y nunca introduce cálculos ni alcance nuevos.
"""
from django import template

register = template.Library()


@register.filter
def motivo_ausencia(tipo, motivos=None):
    """Etiqueta visible del motivo: dict del contexto primero, catálogo después.

    El argumento opcional evita buscar claves dinámicas de diccionario dentro de
    la plantilla; si el selector no lo provee, se usa el catálogo de ``Ausencia``.
    """
    if motivos and tipo in motivos:
        return motivos[tipo]
    from cuentas.models import Ausencia

    try:
        return Ausencia.Motivo(tipo).label
    except ValueError:
        return tipo
