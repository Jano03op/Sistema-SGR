"""Ruta pública de la maqueta de acceso; no implementa autenticación."""

from django.urls import path

from . import views

app_name = 'cuentas'
urlpatterns = [
    path('login/', views.login, name='login'),
]
