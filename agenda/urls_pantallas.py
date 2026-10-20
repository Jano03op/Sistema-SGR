"""Rutas de las pantallas de la agenda con el diseño de Figma (espacio de nombres `agenda:pantallas`)."""
from django.urls import path

from .pantallas import views

app_name = 'pantallas'
urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('avisos/<int:pk>/leer/', views.aviso_leer, name='aviso_leer'),
    path('evidencias/<int:pk>/', views.evidencia, name='evidencia'),
    path('tubo/', views.tubo, name='tubo'),

    # Funcionario (y Delegado, que también asigna)
    path('perfil/', views.perfil, name='perfil'),
    path('compromiso/', views.compromiso_confirmar, name='compromiso'),
    path('actividades/', views.actividades, name='actividades'),
    path('actividades/nueva/', views.actividad_nueva, name='actividad_nueva'),
    path('actividades/<int:pk>/editar/', views.actividad_editar, name='actividad_editar'),
    path('actividades/<int:pk>/evidencia/', views.actividad_evidencia, name='actividad_evidencia'),
    path('actividades/<int:pk>/tubo/', views.actividad_tubo, name='actividad_tubo'),
    path('actividades/<int:pk>/desactivar/', views.actividad_desactivar, name='actividad_desactivar'),

    # Delegado
    path('delegado/', views.dashboard, name='dashboard'),
    path('delegado/ponderaciones/', views.ponderaciones, name='ponderaciones'),
    path('delegado/funcionario/<int:pk>/', views.funcionario_detalle, name='funcionario_detalle'),
    path('delegado/validacion/', views.validacion, name='validacion'),
    path('delegado/validacion/<int:pk>/', views.validar, name='validar'),

    # Coordinador y Administrador
    path('delegaciones/', views.delegaciones, name='delegaciones'),
    path('delegaciones/<int:pk>/', views.delegacion_detalle, name='delegacion_detalle'),
    path('administrador/', views.panel_admin, name='panel_admin'),
]
