"""Presentación del tablero del Coordinador (T1, S1).

Filtros de presentación, sin reglas de cálculo nuevas: reutilizan el porcentaje
que el panel ya calcula y muestra (``agenda.cumplimiento.redondear``) y solo
deciden geometría y semáforo. La barra usa el valor mostrado acotado a 100 %
(sobre ese valor la barra queda llena y el excedente se declara con el badge
«+X% extra») y el semáforo oficial aplica sobre ese mismo porcentaje:
< 50 % rojo, 50–79 % ámbar, 80 % o más esmeralda.
"""
from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


def _porcentaje(valor):
    try:
        return int(Decimal(str(valor)))
    except (InvalidOperation, ValueError):
        return None


@register.filter
def ancho_barra(valor):
    """Ancho de la barra en porcentaje: el valor mostrado, nunca más de 100."""
    numero = _porcentaje(valor)
    if numero is None:
        return 0
    return max(0, min(numero, 100))


@register.filter
def semaforo(valor):
    """Clase del semáforo oficial 0–120 % sobre el valor mostrado."""
    numero = _porcentaje(valor)
    if numero is None:
        return 'dos-seg-warn'
    if numero < 50:
        return 'dos-seg-bad'
    if numero < 80:
        return 'dos-seg-warn'
    return 'dos-seg-ok'


@register.filter
def excedente(valor):
    """Texto del badge «+X% extra», solo por encima del 100 %; vacío en el resto."""
    numero = _porcentaje(valor)
    if numero is not None and numero > 100:
        return f'+{numero - 100}% extra'
    return ''
