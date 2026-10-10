"""Acceso básico, inicio autenticado y administración autorizada de usuarios."""

from django.urls import path

from . import views

app_name = 'cuentas'
urlpatterns = [
    path('login/', views.VistaDeAcceso.as_view(), name='login'),
    path('cuentas/inicio/', views.inicio, name='inicio'),
    path('cuentas/mi-cuenta/', views.mi_cuenta, name='mi_cuenta'),
    path('cuentas/mi-cuenta/contrasena/', views.cambiar_contrasena, name='cambiar_contrasena'),
    path('cuentas/salir/', views.VistaDeSalida.as_view(), name='salir'),
    path('cuentas/usuarios/', views.usuarios_list, name='usuarios_list'),
    path('cuentas/usuarios/nuevo/', views.usuario_crear, name='usuario_crear'),
    path('cuentas/usuarios/<int:pk>/editar/', views.usuario_editar, name='usuario_editar'),
    path('cuentas/usuarios/<int:pk>/eliminar/', views.usuario_eliminar, name='usuario_eliminar'),
]
