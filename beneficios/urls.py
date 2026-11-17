from django.urls import path

from . import vistas

app_name = 'beneficios'
urlpatterns = [
    path('inscripciones/', vistas.listado, name='inscripcion_listado'),
    path('reportes/', vistas.reporte, name='reporte'),
    path('inscripciones/nueva/', vistas.inscribir, name='inscripcion_crear'),
    path('inscripciones/<int:pk>/', vistas.detalle, name='inscripcion_detalle'),
    path('inscripciones/<int:pk>/asignar/', vistas.asignar, name='inscripcion_asignar'),
    path('inscripciones/<int:pk>/validar/', vistas.validar, name='inscripcion_validar'),
    path('inscripciones/<int:pk>/entregar/', vistas.entregar, name='inscripcion_entregar'),
    path('inscripciones/<int:pk>/anular/', vistas.anular, name='inscripcion_anular'),
    path('inscripciones/<int:pk>/confirmar-puntaje/', vistas.confirmar_puntaje,
         name='inscripcion_confirmar_puntaje'),
]
