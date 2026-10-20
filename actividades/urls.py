from django.urls import path

from . import views, vistas_historial

app_name = 'actividades'
urlpatterns = [
    path('asignar/', views.asignar, name='asignar'),
    path('<int:pk>/entregar/', views.entregar, name='entregar'),
    path('mis/', views.mis_actividades, name='mis_actividades'),
    path('nueva/', views.registrar, name='registrar'),
    path('evidencia/<int:pk>/corregir/', views.corregir, name='corregir'),
    path('evidencia/<int:pk>/archivo/', views.archivo_evidencia, name='archivo_evidencia'),
    path('validacion/', views.cola_validacion, name='cola_validacion'),
    path('validacion/<int:pk>/', views.validar, name='validar'),
    path('historial/', views.historial_validaciones, name='historial_validaciones'),
    path('buscar/', views.buscar_codigo, name='buscar_codigo'),
    path('cambios/', vistas_historial.cambios, name='cambios'),
    path('<int:pk>/historial/', vistas_historial.historial_actividad, name='historial_actividad'),
]