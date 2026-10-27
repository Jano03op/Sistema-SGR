"""Filtros de las pantallas de la agenda y la campana de avisos del menú."""
from django import template
from django.template.defaultfilters import floatformat

from agenda.cumplimiento import nivel, redondear

register = template.Library()


@register.filter
def sem(valor):
    """Clase del semáforo del tema: v (verde), a (ámbar) o r (rojo); mismos cortes que el cálculo del equipo."""
    return {"verde": "v", "ambar": "a", "rojo": "r"}[nivel(valor or 0)]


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


@register.inclusion_tag("includes/_campana.html", takes_context=True)
def campana_avisos(context):
    """Campana del menú superior: los avisos del usuario y cuántos le faltan por leer."""
    from agenda.pantallas.avisos import LIMITE, avisos_de, sin_leer

    usuario = getattr(context.get("request"), "user", None)
    if usuario is None or not usuario.is_authenticated:
        return {"avisos": [], "sin_leer": 0}
    avisos = avisos_de(usuario, LIMITE)  # una sola consulta en el caso normal (se muestra en cada página)
    pendientes = sum(1 for a in avisos if not a.leido) if len(avisos) < LIMITE else sin_leer(usuario)
    return {"avisos": avisos, "sin_leer": pendientes}
