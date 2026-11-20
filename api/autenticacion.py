"""Vistas del token JWT con límite de intentos.

Son las mismas vistas de SimpleJWT, pero con un límite de peticiones por minuto
para que nadie pueda probar miles de contraseñas seguidas (fuerza bruta).
"""
from drf_spectacular.utils import extend_schema
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView


@extend_schema(tags=['Autenticación'])
class ObtenerTokenView(TokenObtainPairView):
    """Recibe correo y contraseña y entrega dos tokens: access (15 min) y refresh (1 día)."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'token'


@extend_schema(tags=['Autenticación'])
class RefrescarTokenView(TokenRefreshView):
    """Recibe el refresh y entrega un access nuevo (y un refresh nuevo, porque se rotan)."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'token'
