"""Política pura: las banderas técnicas nunca conceden autoridad del producto."""

from django.core.exceptions import PermissionDenied

from .validadores import Rol


def es_administrador(usuario):
    return bool(usuario.is_authenticated and usuario.is_active and usuario.rol == Rol.ADMINISTRADOR)


def exigir_administrador(usuario):
    if not es_administrador(usuario):
        raise PermissionDenied("Solo un Administrador activo puede administrar usuarios.")


# --------------------------------------------------------------------------------------------------
# Gestión de usuarios y delegaciones por Coordinador y Delegado (el Administrador conserva su propio CRUD).
#   Coordinador: usuarios que no sean Administrador (puede asignar Coordinador, Delegado o Funcionario), con eliminación
#                física cuando las reglas lo permiten, y las delegaciones, igual que el Administrador.
#   Delegado:    solo Funcionarios de su propia delegación; crea, edita, desactiva y reactiva, sin eliminar.
# --------------------------------------------------------------------------------------------------
ROLES_ASIGNABLES = {
    Rol.COORDINADOR: (Rol.COORDINADOR, Rol.DELEGADO, Rol.FUNCIONARIO),
    Rol.DELEGADO: (Rol.FUNCIONARIO,),
}


def _activo(usuario):
    return bool(usuario.is_authenticated and usuario.is_active)


def puede_gestionar_usuarios(usuario):
    """Coordinador activo, o Delegado activo con delegación (su ámbito de gestión)."""
    if not _activo(usuario):
        return False
    return usuario.rol == Rol.COORDINADOR or (usuario.rol == Rol.DELEGADO and usuario.delegacion_id is not None)


def exigir_gestor_de_usuarios(usuario):
    if not puede_gestionar_usuarios(usuario):
        raise PermissionDenied("Solo un Coordinador o un Delegado activo puede gestionar usuarios desde aquí.")


def roles_asignables(usuario):
    return ROLES_ASIGNABLES.get(usuario.rol, ()) if puede_gestionar_usuarios(usuario) else ()


def puede_gestionar_a(actor, objetivo):
    """¿La cuenta `objetivo` está dentro del ámbito de gestión de `actor`?"""
    if not puede_gestionar_usuarios(actor):
        return False
    if actor.rol == Rol.COORDINADOR:
        return objetivo.rol != Rol.ADMINISTRADOR
    return objetivo.rol == Rol.FUNCIONARIO and objetivo.delegacion_id == actor.delegacion_id


def puede_eliminar_usuarios(actor):
    """El Delegado desactiva y reactiva; no elimina."""
    return puede_gestionar_usuarios(actor) and actor.rol == Rol.COORDINADOR


def puede_administrar_delegaciones(usuario):
    """Administrador y Coordinador activos administran el catálogo de delegaciones (los cargos son solo del Administrador)."""
    return bool(_activo(usuario) and usuario.rol in (Rol.ADMINISTRADOR, Rol.COORDINADOR))
