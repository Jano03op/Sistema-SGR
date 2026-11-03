from django.urls import path
from . import views, vistas_comunitarias, vistas_alertas, vistas_felicitaciones_reclamos

app_name = 'organizacion'
urlpatterns = [
    path('felicitaciones-reclamos/', vistas_felicitaciones_reclamos.lista, name='felicitacion_reclamo_list'),
    path('felicitaciones-reclamos/nueva/', vistas_felicitaciones_reclamos.formulario, name='felicitacion_reclamo_create'),
    path('felicitaciones-reclamos/<int:pk>/', vistas_felicitaciones_reclamos.detalle, name='felicitacion_reclamo_detail'),
    path('reglas-alerta/', vistas_alertas.lista, name='regla_alerta_list'),
    path('reglas-alerta/nueva/', vistas_alertas.formulario, name='regla_alerta_create'),
    path('reglas-alerta/<int:pk>/editar/', vistas_alertas.formulario, name='regla_alerta_update'),
    path('reglas-alerta/<int:pk>/desactivar/', vistas_alertas.estado, {'activa': False}, name='regla_alerta_desactivar'),
    path('reglas-alerta/<int:pk>/activar/', vistas_alertas.estado, {'activa': True}, name='regla_alerta_activar'),
    path('comunitarias/', vistas_comunitarias.lista, name='comunitaria_list'),
    path('comunitarias/nueva/', vistas_comunitarias.formulario, name='comunitaria_create'),
    path('comunitarias/<int:pk>/editar/', vistas_comunitarias.formulario, name='comunitaria_update'),
    path('comunitarias/<int:pk>/desactivar/', vistas_comunitarias.estado, {'activa': False}, name='comunitaria_delete'),
    path('comunitarias/<int:pk>/activar/', vistas_comunitarias.estado, {'activa': True}, name='comunitaria_activar'),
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
