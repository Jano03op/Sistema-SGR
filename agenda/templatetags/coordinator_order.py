"""Presentation of the combined control using the existing GET order pairs."""
from django import template

register = template.Library()


@register.simple_tag
def coordinator_order(campos, orden, sentido):
    campos = dict(campos)
    cumplimiento = 'cumplimiento' if 'cumplimiento' in campos else 'cumplimiento_cargo'
    opciones = [
        ('nombre', 'asc', 'Nombre A–Z'),
        (cumplimiento, 'desc', 'Mayor cumplimiento'),
        (cumplimiento, 'asc', 'Menor cumplimiento'),
        ('total', 'desc', 'Más actividades'),
    ]
    if not any((campo, direccion) == (orden, sentido) for campo, direccion, _ in opciones):
        direccion = 'ascendente' if sentido == 'asc' else 'descendente'
        opciones.append((orden, sentido, f'{campos[orden]} · {direccion}'))
    return [
        {'campo': campo, 'sentido': direccion, 'etiqueta': etiqueta,
         'elegida': (campo, direccion) == (orden, sentido)}
        for campo, direccion, etiqueta in opciones
    ]
