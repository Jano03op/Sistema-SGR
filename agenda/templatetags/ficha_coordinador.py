"""Ficha resumen del Coordinador (T2, S2–S6): presentación de lecturas canónicas.

Solo traduce datos ya calculados por el selector del backend (T1): etiqueta el
motivo de una ausencia con el catálogo del modelo cuando el contexto no trae el
diccionario ``motivos_ausencia``, y nunca introduce alcance ni aritmética de
negocio nueva. La única multiplicación permitida es de presentación: el filtro
``puntos`` formatea el conteo del desglose usando las constantes canónicas de
``agenda.reconocimientos`` para que la plantilla no repita números fijos.
"""
from decimal import Decimal, InvalidOperation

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


@register.filter
def puntos(cantidad, tipo):
    """Valor del desglose en puntos con unidad y signo: N × constante canónica.

    Multiplica el conteo real por ``PUNTOS_FELICITACION`` o ``PUNTOS_RECLAMO`` de
    ``agenda.reconocimientos`` (nunca números fijos en la plantilla); el ajuste
    neto sigue viniendo calculado de T1. Cero queda sin signo: «0 pts».
    """
    from agenda.reconocimientos import PUNTOS_FELICITACION, PUNTOS_RECLAMO

    constantes = {'felicitacion': PUNTOS_FELICITACION, 'reclamo': PUNTOS_RECLAMO}
    constante = constantes.get(tipo)
    if constante is None:
        return '0 pts'
    total = constante * Decimal(str(cantidad or 0))
    return '0 pts' if not total else f'{total:+} pts'


@register.filter
def trazo_dona(valor):
    """Longitud del arco SVG en la escala visual 0–100 % (tope en 100).

    Recibe el porcentaje ya redondeado con ``agenda.cumplimiento.redondear`` y solo
    decide la geometría: sobre 100 % el arco queda completo y el excedente se declara
    con el badge «+X% extra», sin recortar el resultado mostrado.
    """
    try:
        numero = int(Decimal(str(valor)))
    except (InvalidOperation, TypeError, ValueError):
        numero = 0
    porcentaje = max(0, min(numero, 100))
    return format(Decimal(porcentaje) * Decimal('263.9') / Decimal('100'), '.2f')
