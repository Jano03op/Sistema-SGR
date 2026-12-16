"""Rutas versionadas de la API móvil: /api/movil/v1/..."""
from django.urls import path

from . import vistas

app_name = 'api_movil'
urlpatterns = [
    path('sesion/', vistas.sesion, name='sesion'),
    path('perfil/', vistas.perfil, name='perfil'),
    path('actividades/', vistas.actividades, name='actividades'),
    path('actividades/<int:pk>/evidencia/', vistas.evidencia, name='evidencia'),
    path('compromisos/', vistas.compromisos, name='compromisos'),
    path('compromisos/<int:pk>/foto/', vistas.foto_compromiso, name='foto_compromiso'),
    path('items/', vistas.items, name='items'),
    path('cabecera/', vistas.cabecera, name='cabecera'),
]
