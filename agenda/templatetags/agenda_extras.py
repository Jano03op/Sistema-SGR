"""Formato de la agenda; porcentajes CSS/SVG siempre sin separador local."""
from decimal import Decimal

from django import template

from agenda.cumplimiento import nivel, redondear

register = template.Library()


@register.filter
def entero(valor):
    return redondear(valor)


@register.filter
def sem(valor):
    return {'verde': 'v', 'ambar': 'a', 'rojo': 'r'}[nivel(valor)]


@register.filter
def trazo(valor):
    return format(Decimal(redondear(valor)) * Decimal('2.639'), '.2f')


@register.filter
def meta(valor):
    numero = Decimal(valor)
    if numero % 1 == 0:
        return str(int(numero))
    return format(numero.quantize(Decimal('.01')), 'f').rstrip('0').rstrip('.')


@register.filter
def iniciales(usuario):
    return ''.join(parte[:1] for parte in (usuario.first_name, usuario.last_name)).upper()
