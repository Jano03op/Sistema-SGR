from django import template
from django.template.defaultfilters import floatformat

from portal.contexto import umbrales_actuales
from portal.cumplimiento import nivel, redondear

register = template.Library()


def _nivel(valor):
    verde, ambar = umbrales_actuales()
    return nivel(valor or 0, verde, ambar)


@register.filter
def sem(valor):
    """Clase del semáforo del tema: v (verde), a (ámbar) o r (rojo)."""
    return {"verde": "v", "ambar": "a", "rojo": "r"}[_nivel(valor)]


@register.filter
def trazo(valor, circunferencia="263.9"):
    try:
        return f"{(min(100, max(0, redondear(valor))) / 100) * float(circunferencia):.1f}"
    except Exception:
        return "0.0"


@register.filter
def estado_clase(estado):
    return {"Por hacer": "", "En curso": "azul", "Finalizado": "ok", "En revisión": "wa"}.get(estado, "")


@register.filter
def meta(valor):
    """Meta con hasta un decimal (45 -> 45, 6.666 -> 6,7)."""
    return floatformat(valor, "-1")


@register.filter
def num(valor):
    return floatformat(valor, "-2")


@register.filter
def clave(diccionario, llave):
    try:
        return diccionario.get(llave)
    except AttributeError:
        return None


@register.filter
def iniciales(usuario):
    nombre = (getattr(usuario, "first_name", "") or "")[:1]
    apellido = (getattr(usuario, "last_name", "") or "")[:1]
    return f"{nombre}{apellido}".upper() or "?"
