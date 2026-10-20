"""Contexto común de las pantallas de la agenda: avisos del usuario y referencias del semáforo."""
from django.shortcuts import render

from .avisos import avisos_de, sin_leer

UMBRAL_VERDE, UMBRAL_AMBAR = 80, 60  # los mismos del cálculo del equipo (portal.cumplimiento.nivel)


def render_agenda(request, plantilla, contexto=None, status=200):
    datos = {
        "umbral_verde": UMBRAL_VERDE,
        "umbral_ambar": UMBRAL_AMBAR,
        "avisos": avisos_de(request.user),
        "avisos_sin_leer": sin_leer(request.user),
    }
    datos.update(contexto or {})
    return render(request, plantilla, datos, status=status)
