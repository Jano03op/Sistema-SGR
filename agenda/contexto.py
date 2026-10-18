"""Contexto común de las pantallas de la agenda: avisos y umbrales del semáforo."""
import threading

from django.shortcuts import render

from .avisos import avisos_de, sin_leer
from .cumplimiento import umbrales

_estado = threading.local()


def umbrales_actuales():
    return getattr(_estado, "umbrales", (80, 60))


def render_agenda(request, plantilla, contexto=None, status=200):
    verde, ambar = umbrales()
    _estado.umbrales = (verde, ambar)
    datos = {
        "umbral_verde": verde,
        "umbral_ambar": ambar,
        "avisos": avisos_de(request.user),
        "avisos_sin_leer": sin_leer(request.user),
    }
    datos.update(contexto or {})
    return render(request, plantilla, datos, status=status)
