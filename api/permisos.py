"""Permisos de la API: reutilizan los mismos perfiles y capacidades de la web.

La regla tiene dos capas, igual que en la interfaz web:
1. Capacidad del perfil (cuentas.grupos): qué módulo puede usar cada rol.
2. Alcance (get_queryset de cada ViewSet): qué filas ve, por ejemplo solo su delegación.
"""
from rest_framework.permissions import SAFE_METHODS, BasePermission

from cuentas.grupos import tiene_capacidad
from cuentas.validadores import Rol


def es_admin(usuario):
    return usuario.is_authenticated and usuario.rol == Rol.ADMINISTRADOR


class PerfilVigente(BasePermission):
    """Cuenta activa con uno de los cuatro roles; Delegado y Funcionario con delegación activa."""

    message = 'La cuenta no está habilitada para usar la API.'

    def has_permission(self, request, view):
        usuario = request.user
        if not usuario or not usuario.is_authenticated or not usuario.is_active:
            return False
        if usuario.rol not in Rol.values:
            return False
        if usuario.rol in (Rol.DELEGADO, Rol.FUNCIONARIO):
            return bool(usuario.delegacion_id and usuario.delegacion.activa)
        return True


class CapacidadPerfil(BasePermission):
    """Lectura y escritura según la capacidad del perfil que declara cada ViewSet.

    En el ViewSet:
      capacidad_lectura = None       -> cualquier perfil vigente puede leer
      capacidad_escritura = 'cargos' -> solo perfiles con esa capacidad escriben
      roles_escritura = (Rol.X, ...) -> opcional, restringe además por rol
    """

    message = 'Su perfil no tiene permiso para esta operación.'

    def has_permission(self, request, view):
        usuario = request.user
        if request.method in SAFE_METHODS:
            capacidad = getattr(view, 'capacidad_lectura', None)
            return capacidad is None or tiene_capacidad(usuario, capacidad)
        capacidad = getattr(view, 'capacidad_escritura', None)
        roles = getattr(view, 'roles_escritura', None)
        if roles is not None and usuario.rol not in roles:
            return False
        return capacidad is not None and tiene_capacidad(usuario, capacidad)
