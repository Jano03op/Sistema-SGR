"""Servicios de gestión de usuarios para Coordinador y Delegado.

Son independientes de `servicios.py` (el CRUD exclusivo del Administrador no cambia). Cada mutación se serializa como allí,
revalida la autoridad del actor y comprueba el ámbito: el Coordinador no toca cuentas de Administrador y el Delegado solo
cuentas de Funcionario de su delegación.
"""
from contextlib import contextmanager

from django.contrib.admin.models import LogEntry
from django.contrib.auth.password_validation import validate_password
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connection, transaction
from django.db.models import F, Q

from .contratos import CAMPOS_USUARIO, estado_usuario
from .models import Usuario
from .permisos import (
    exigir_gestor_de_usuarios, puede_eliminar_usuarios, puede_gestionar_a, roles_asignables,
)
from .servicios import ConflictoUsuario, validar_datos
from .validadores import Rol


def usuarios_a_cargo(actor):
    """Cuentas que `actor` puede ver y gestionar (consulta ordenada, con delegación y cargo)."""
    consulta = Usuario.objects.select_related("delegacion", "cargo").order_by("email", "pk")
    if not actor.is_authenticated or not actor.is_active:
        return consulta.none()
    if actor.rol == Rol.COORDINADOR:
        return consulta.exclude(rol=Rol.ADMINISTRADOR)
    if actor.rol == Rol.DELEGADO and actor.delegacion_id is not None:
        return consulta.filter(rol=Rol.FUNCIONARIO, delegacion_id=actor.delegacion_id)
    return consulta.none()


@contextmanager
def gestion_serializada(actor):
    """Serializa la escritura y devuelve al actor tal como está persistido ahora (autoridad revalidada)."""
    if not actor.is_authenticated or not actor.pk:
        raise PermissionDenied("La cuenta no está autorizada.")
    with transaction.atomic():
        if connection.vendor == "sqlite":
            Usuario.objects.filter(pk=actor.pk).update(rol=F("rol"))  # toma el bloqueo de escritura antes de leer
        elif connection.features.has_select_for_update:
            list(Usuario.objects.select_for_update().order_by("pk").values_list("pk", flat=True))
        else:
            raise ConflictoUsuario("La base no admite la protección requerida.")
        vigente = Usuario.objects.filter(pk=actor.pk).first()
        if vigente is None:
            raise PermissionDenied("La cuenta no está autorizada.")
        exigir_gestor_de_usuarios(vigente)
        yield vigente


def _exigir_asignacion(vigente, datos):
    """El rol y la delegación que se quieren asignar deben estar dentro de lo que el actor puede dar."""
    if datos["rol"] not in roles_asignables(vigente):
        raise PermissionDenied("No puede asignar ese rol.")
    if vigente.rol == Rol.DELEGADO:
        delegacion = datos.get("delegacion")
        delegacion_id = getattr(delegacion, "pk", delegacion)
        if delegacion_id != vigente.delegacion_id:
            raise PermissionDenied("Solo puede administrar cuentas de su propia delegación.")


def crear_usuario_a_cargo(actor, datos):
    with gestion_serializada(actor) as vigente:
        validar_datos(datos)
        _exigir_asignacion(vigente, datos)
        clave = datos.get("contrasena1")
        if not clave:
            raise ValidationError("La contraseña es obligatoria.")
        return Usuario.objects.create_user(
            password=clave, **{campo: datos[campo] for campo in CAMPOS_USUARIO},
        )


def editar_usuario_a_cargo(actor, usuario_id, datos, estado_original):
    with gestion_serializada(actor) as vigente:
        validar_datos(datos)
        usuario = Usuario.objects.get(pk=usuario_id)
        if estado_usuario(usuario) != estado_original:
            raise ConflictoUsuario("La cuenta cambió. Recargue antes de reintentar.")
        if not puede_gestionar_a(vigente, usuario):
            raise PermissionDenied("Esa cuenta está fuera de su ámbito.")
        _exigir_asignacion(vigente, datos)
        if vigente.pk == usuario.pk and (not datos["is_active"] or datos["rol"] != usuario.rol):
            raise ValidationError("No puede desactivar su propia cuenta ni cambiar su propio rol.")
        for campo in CAMPOS_USUARIO:
            setattr(usuario, campo, datos[campo])
        usuario.normalizar_identidad()
        clave = datos.get("contrasena1")
        if clave:
            validate_password(clave, usuario)
            usuario.set_password(clave)
        campos = CAMPOS_USUARIO + (("password",) if clave else ())
        usuario.save(update_fields=campos)
        return usuario


def cambiar_estado_a_cargo(actor, usuario_id, activo):
    """Desactiva o reactiva una cuenta del ámbito del actor (la reactivación exige catálogos activos)."""
    with gestion_serializada(actor) as vigente:
        usuario = Usuario.objects.get(pk=usuario_id)
        if not puede_gestionar_a(vigente, usuario):
            raise PermissionDenied("Esa cuenta está fuera de su ámbito.")
        if vigente.pk == usuario.pk and not activo:
            raise ValidationError("No puede desactivar su propia cuenta.")
        usuario.is_active = activo
        usuario.save(update_fields=["is_active"])
        return usuario


def eliminar_usuario_a_cargo(actor, usuario_id):
    with gestion_serializada(actor) as vigente:
        if not puede_eliminar_usuarios(vigente):
            raise PermissionDenied("Su rol puede desactivar cuentas, no eliminarlas.")
        usuario = Usuario.objects.get(pk=usuario_id)
        if not puede_gestionar_a(vigente, usuario):
            raise PermissionDenied("Esa cuenta está fuera de su ámbito.")
        if vigente.pk == usuario.pk:
            raise ValidationError("No puede eliminar su propia cuenta.")
        tipo = ContentType.objects.get_for_model(Usuario)
        if LogEntry.objects.filter(Q(user_id=usuario.pk) | Q(content_type=tipo, object_id=str(usuario.pk))).exists():
            raise ValidationError("La cuenta tiene referencias históricas. Desactívela en lugar de eliminarla.")
        usuario.delete()
