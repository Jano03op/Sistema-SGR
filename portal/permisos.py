"""Autorización por rol en el servidor: ocultar un menú no protege una ruta."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from cuentas.validadores import Rol
from cuentas.views import limpiar_sesion_invalida

INICIO_POR_ROL = {
    Rol.ADMINISTRADOR: "portal:panel_admin",
    Rol.COORDINADOR: "portal:delegaciones",
    Rol.DELEGADO: "portal:dashboard",
    Rol.FUNCIONARIO: "portal:perfil",
}


def rol_requerido(*roles):
    """Anónimo -> login; usuario inactivo o de otro rol -> 403. Sin roles: cualquier rol válido."""

    def decorador(vista):
        @limpiar_sesion_invalida
        @login_required(login_url="cuentas:login")
        @wraps(vista)
        def envoltorio(request, *args, **kwargs):
            usuario = request.user
            if not usuario.is_active or usuario.rol not in Rol.values:
                raise PermissionDenied("La cuenta no tiene un rol válido.")
            if roles and usuario.rol not in roles:
                raise PermissionDenied("Tu rol no tiene permiso para esta sección.")
            return vista(request, *args, **kwargs)

        return envoltorio

    return decorador
