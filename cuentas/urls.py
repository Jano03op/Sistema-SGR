"""Acceso básico, inicio autenticado y administración autorizada de usuarios."""

from django.contrib.auth.views import PasswordResetCompleteView, PasswordResetDoneView
from django.urls import path

from .recuperacion import ConfirmarRecuperacion, SolicitarRecuperacion

from . import views, views_gestion

app_name = 'cuentas'
urlpatterns = [
    path('login/', views.VistaDeAcceso.as_view(), name='login'),
    path('cuentas/recuperar/', SolicitarRecuperacion.as_view(), name='recuperar_contrasena'),
    path('cuentas/recuperar/enviado/', PasswordResetDoneView.as_view(template_name='cuentas/recuperacion_enviada.html'), name='recuperacion_enviada'),
    path('cuentas/recuperar/<uidb64>/<token>/', ConfirmarRecuperacion.as_view(), name='recuperacion_confirmar'),
    path('cuentas/recuperacion-completa/', PasswordResetCompleteView.as_view(template_name='cuentas/recuperacion_completa.html'), name='recuperacion_completa'),
    path('cuentas/inicio/', views.inicio, name='inicio'),
    path('cuentas/mi-cuenta/', views.mi_cuenta, name='mi_cuenta'),
    path('cuentas/mi-cuenta/contrasena/', views.cambiar_contrasena, name='cambiar_contrasena'),
    path('cuentas/salir/', views.VistaDeSalida.as_view(), name='salir'),
    path('cuentas/usuarios/', views.usuarios_list, name='usuarios_list'),
    path('cuentas/usuarios/nuevo/', views.usuario_crear, name='usuario_crear'),
    path('cuentas/usuarios/<int:pk>/editar/', views.usuario_editar, name='usuario_editar'),
    path('cuentas/usuarios/<int:pk>/eliminar/', views.usuario_eliminar, name='usuario_eliminar'),

    # Gestión de usuarios del Coordinador (cuentas que no son de Administrador) y del Delegado (Funcionarios de su delegación)
    path('cuentas/gestion/usuarios/', views_gestion.gestion_usuarios_list, name='gestion_usuarios_list'),
    path('cuentas/gestion/usuarios/nuevo/', views_gestion.gestion_usuario_crear, name='gestion_usuario_crear'),
    path('cuentas/gestion/usuarios/<int:pk>/editar/', views_gestion.gestion_usuario_editar, name='gestion_usuario_editar'),
    path('cuentas/gestion/usuarios/<int:pk>/desactivar/', views_gestion.gestion_usuario_desactivar, name='gestion_usuario_desactivar'),
    path('cuentas/gestion/usuarios/<int:pk>/activar/', views_gestion.gestion_usuario_activar, name='gestion_usuario_activar'),
    path('cuentas/gestion/usuarios/<int:pk>/eliminar/', views_gestion.gestion_usuario_eliminar, name='gestion_usuario_eliminar'),
]
