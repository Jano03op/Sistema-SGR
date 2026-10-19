from django.urls import path
from . import views

app_name = 'indicadores'
urlpatterns = [
    path('pautas/', views.pautas, name='pautas'),
    path('periodos/', views.periodos, name='periodos'),
]
