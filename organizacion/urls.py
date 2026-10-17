from django.urls import path
from . import views

app_name = 'organizacion'
urlpatterns = [
    path('delegaciones/',views.DelegacionListView.as_view(),name='delegacion_list'),
    path('nueva-delegacion/',views.DelegacionCreateView.as_view(),name='delegacion_create'),
    path('editar-delegacion/<int:pk>/',views.DelegacionUpdateView.as_view(),name='delegacion_update'),
    path('cargos/',views.CargoListView.as_view(),name='cargo_list'),
    path('nuevo-cargo/',views.CargoCreateView.as_view(),name='cargo_create'),
    path('editar-cargo/<int:pk>/',views.CargoUpdateView.as_view(),name='cargo_update'),
    path('desactivar-cargo/<int:pk>/',views.CargoDeleteView.as_view(),name='cargo_delete'),
    path('activar-cargo/<int:pk>/',views.CargoActivarView.as_view(),name='cargo_activar'),
    path('desactivar-delegacion/<int:pk>/',views.DelegacionDeleteView.as_view(),name='delegacion_delete'),
    path('activar-delegacion/<int:pk>/',views.DelegacionActivarView.as_view(),name='delegacion_activar'),
]
