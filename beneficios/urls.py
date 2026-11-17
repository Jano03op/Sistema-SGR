from django.urls import path

from . import vistas

app_name = 'beneficios'
urlpatterns = [
    path('inscripciones/nueva/', vistas.inscribir, name='inscripcion_crear'),
]
