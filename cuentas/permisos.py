"""Política pura: las banderas técnicas nunca conceden autoridad del producto."""

from django.core.exceptions import PermissionDenied

from .validadores import Rol


def es_superadmin(usuario):
    return bool(usuario.is_authenticated and usuario.is_active and usuario.rol == Rol.SUPERADMIN)


def exigir_superadmin(usuario):
    if not es_superadmin(usuario):
        raise PermissionDenied("Solo un Superadmin activo puede administrar usuarios.")
