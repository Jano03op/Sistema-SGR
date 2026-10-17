from django.urls import path
from . import views
"""Espacio de nombres reservado; módulo todavía sin rutas operativas."""

app_name = 'indicadores'
urlpatterns = [
    path('items/', views.ItemListView.as_view(), name='item-list'),
    path('items_nuevo/', views.ItemCreateView.as_view(), name='item-create'),
    path('items/<int:pk>/editar/', views.ItemUpdateView.as_view(), name='item-update'),
    path('items/<int:pk>/desactivar/', views.ItemDeleteView.as_view(), name='item-delete'),
    path('items/<int:pk>/activar/', views.ItemActivarView.as_view(), name='item-activar'),
    path('meta/', views.MetaItemListView.as_view(), name='meta-list'),
    path('nueva-meta/', views.MetaItemCreateView.as_view(), name='meta-create'),
    path('meta/<int:pk>/editar/', views.MetaItemUpdateView.as_view(), name='meta-update'),
    path('periodos/', views.PeriodoListView.as_view(), name='periodo-list'),
    path('nuevo-periodo/', views.PeriodoCreateView.as_view(), name='periodo-create'),
    path('periodo/<int:pk>/editar/', views.PeriodoUpdateView.as_view(), name='periodo-update'),
    path('periodo/<int:pk>/abrir/', views.PeriodoAbrirView.as_view(), name='periodo-abrir'),
    path('periodo/<int:pk>/cerrar/', views.PeriodoCerrarView.as_view(), name='periodo-cerrar'),
]
