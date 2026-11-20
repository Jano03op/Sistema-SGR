"""Rutas de la API REST. Todo lo de aquí cuelga de /api/."""
from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from .autenticacion import ObtenerTokenView, RefrescarTokenView
from . import views

app_name = 'api'

# El router crea solo las rutas /recurso/ y /recurso/<id>/ de cada ViewSet.
router = DefaultRouter()
router.register('delegaciones', views.DelegacionViewSet)
router.register('cargos', views.CargoViewSet)
router.register('categorias', views.CategoriaViewSet)
router.register('organizaciones', views.OrganizacionViewSet)
router.register('personas', views.PersonaViewSet)
router.register('felicitaciones-reclamos', views.FelicitacionReclamoViewSet, basename='felicitacionreclamo')
router.register('reglas-alerta', views.ReglaAlertaViewSet)
router.register('periodos', views.PeriodoViewSet)
router.register('items', views.ItemViewSet)
router.register('metas', views.MetaViewSet)
router.register('usuarios', views.UsuarioViewSet)
router.register('actividades', views.ActividadViewSet, basename='actividad')
router.register('solicitudes', views.SolicitudViewSet, basename='solicitud')


urlpatterns = [
    # Documentación: esquema OpenAPI y Swagger con el botón Authorize.
    path('esquema/', SpectacularAPIView.as_view(), name='esquema'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='api:esquema'), name='docs'),

    # Token JWT: obtener (con correo y contraseña) y renovar.
    path('token/', ObtenerTokenView.as_view(), name='token'),
    path('refresca/', RefrescarTokenView.as_view(), name='refresca'),

    # Datos de quien está usando el token.
    path('yo/', views.YoView.as_view(), name='yo'),
]

urlpatterns += router.urls
