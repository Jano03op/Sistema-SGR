"""Acceso básico e inicio autenticado, sin operaciones de negocio."""

from django.urls import path

from . import views

app_name = 'cuentas'
urlpatterns = [
    path('login/', views.VistaDeAcceso.as_view(), name='login'),
    path('cuentas/inicio/', views.inicio, name='inicio'),
    path('cuentas/salir/', views.VistaDeSalida.as_view(), name='salir'),
]
