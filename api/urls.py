"""Rutas de la API REST. Todo lo de aquí cuelga de /api/."""
from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

app_name = 'api'

urlpatterns = [
    # Documentación: esquema OpenAPI y Swagger con el botón Authorize.
    path('esquema/', SpectacularAPIView.as_view(), name='esquema'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='api:esquema'), name='docs'),

    # PASO 1 (tú): rutas del token JWT.

    # PASO 2 (tú): rutas de los endpoints.
]
