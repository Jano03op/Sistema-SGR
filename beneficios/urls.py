from django.urls import path

from . import vistas

app_name = 'beneficios'
urlpatterns = [
    path('inscripciones/nueva/', vistas.inscribir, name='inscripcion_crear'),
    path('inscripciones/<int:pk>/', vistas.detalle, name='inscripcion_detalle'),
    path('inscripciones/<int:pk>/asignar/', vistas.asignar, name='inscripcion_asignar'),
]
