"""Rutas de la API REST. Todo lo de aquí cuelga de /api/."""
from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenObtainPairView,TokenRefreshView
from rest_framework.routers import DefaultRouter
from .views import DelegacionViewSet
app_name = 'api'
router=DefaultRouter()
router.register('delegaciones',DelegacionViewSet)


urlpatterns = [
    # Documentación: esquema OpenAPI y Swagger con el botón Authorize.
    path('esquema/', SpectacularAPIView.as_view(), name='esquema'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='api:esquema'), name='docs'),

    # PASO 1 (tú): rutas del token JWT.
    path('token/', TokenObtainPairView.as_view(), name='token'),
    path('refresca/', TokenRefreshView.as_view(), name='refresca'),
    
    # PASO 2 (tú): rutas de los endpoints.
]

urlpatterns += router.urls