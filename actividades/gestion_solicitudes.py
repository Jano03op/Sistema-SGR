"""Transactional request operations with fresh identity and revision checks."""
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404

from cuentas.models import Usuario
from cuentas.validadores import Rol
from .solicitudes import Solicitud, MovimientoSolicitud

CONFLICTO = "La solicitud cambió. Recargue antes de reintentar."


def identidad(usuario):
    usuario = Usuario.objects.get(pk=usuario.pk)
    if not usuario.is_active or usuario.rol not in (Rol.FUNCIONARIO, Rol.DELEGADO):
        raise PermissionDenied
    return usuario


def visibles(usuario):
    consulta = Solicitud.objects.select_related("funcionario", "item", "actividad__evidencia")
    if usuario.rol == Rol.FUNCIONARIO:
        return consulta.filter(funcionario=usuario)
    if usuario.rol == Rol.DELEGADO:
        return consulta.filter(funcionario__delegacion_id=usuario.delegacion_id)
    raise PermissionDenied


def reclamar(usuario, pk, revision):
    solicitud = get_object_or_404(visibles(usuario), pk=pk)
    # First write claims this version, including on SQLite where row locks are unavailable.
    if not Solicitud.objects.filter(pk=pk, revision=revision).update(revision=F("revision") + 1):
        raise ValidationError(CONFLICTO)
    solicitud.refresh_from_db()
    return solicitud


def registrar_movimiento(solicitud, usuario, detalle):
    MovimientoSolicitud.objects.create(solicitud=solicitud, actor=usuario, detalle=detalle)


@transaction.atomic
def registrar(usuario, solicitud):
    usuario = identidad(usuario)
    if usuario.rol == Rol.FUNCIONARIO:
        solicitud.funcionario = usuario
    elif solicitud.funcionario.delegacion_id != usuario.delegacion_id:
        raise PermissionDenied
    solicitud.creador = usuario
    solicitud.estado = Solicitud.Estado.INGRESADO
    solicitud.full_clean()
    from .cupos import admitir
    with admitir(solicitud.funcionario_id):
        solicitud.save()
        registrar_movimiento(solicitud, usuario, "Ingresado · Responsable: " + solicitud.funcionario.get_full_name())
        return solicitud


@transaction.atomic
def enviar_foto(usuario, pk, revision, foto, tipo_declarado='', beneficiario_declarado=''):
    usuario = identidad(usuario)
    if usuario.rol != Rol.FUNCIONARIO:
        raise PermissionDenied
    solicitud = reclamar(usuario, pk, revision)
    if solicitud.estado in (Solicitud.Estado.POR_VERIFICAR, Solicitud.Estado.REALIZADO):
        raise ValidationError("La foto ya fue enviada para verificar.")
    solicitud.tipo_declarado = tipo_declarado or solicitud.tipo_declarado
    solicitud.beneficiario_declarado = beneficiario_declarado or solicitud.beneficiario_declarado
    if (solicitud.tipo_declarado not in ('ejecucion', 'preparacion') or
            solicitud.beneficiario_declarado not in ('otro', 'delegado')):
        raise ValidationError('Declare el tipo de gestión y el beneficiario antes de enviar la foto.')
    solicitud.foto = foto
    solicitud.estado = Solicitud.Estado.POR_VERIFICAR
    solicitud.full_clean()
    # Claim and validate before ImageField writes to storage.
    solicitud.save(update_fields=["foto", "estado", "tipo_declarado", "beneficiario_declarado"])
    registrar_movimiento(solicitud, usuario, "Foto enviada · Por verificar · Tipo: " +
                         solicitud.get_tipo_declarado_display() + " · Beneficiario: " +
                         solicitud.get_beneficiario_declarado_display())
    return solicitud


@transaction.atomic
def revisar(usuario, pk, revision, accion, motivo=""):
    from django.utils import timezone
    from .models import Actividad, Evidencia

    usuario = identidad(usuario)
    if usuario.rol != Rol.DELEGADO:
        raise PermissionDenied
    solicitud = reclamar(usuario, pk, revision)
    if solicitud.estado != Solicitud.Estado.POR_VERIFICAR:
        raise ValidationError("Solo se puede revisar una solicitud por verificar.")
    if accion == "rechazar":
        if not motivo.strip():
            raise ValidationError("El motivo del rechazo es obligatorio.")
        solicitud.estado = Solicitud.Estado.EN_PROCESO
        solicitud.save(update_fields=["estado"])
        registrar_movimiento(solicitud, usuario, "Foto rechazada · " + motivo)
        return solicitud
    if accion != "aprobar":
        raise ValidationError("Acción desconocida.")
    # Reuse canonical validation/code generation and the original protected file;
    # no second storage write is needed, and a failed decision rolls back every row.
    solicitud.full_clean()
    actividad = Actividad.objects.create(
        funcionario=solicitud.funcionario, item=solicitud.item,
        fecha=timezone.localdate(), descripcion=solicitud.descripcion,
        contacto=solicitud.contacto, telefono=solicitud.telefono,
        tipo_declarado=solicitud.tipo_declarado, beneficiario_declarado=solicitud.beneficiario_declarado)
    evidencia = Evidencia.objects.create(actividad=actividad, archivo=solicitud.foto.name)
    evidencia.aprobar(usuario)
    solicitud.actividad = actividad
    solicitud.estado = Solicitud.Estado.REALIZADO
    solicitud.save(update_fields=["actividad", "estado"])
    registrar_movimiento(solicitud, usuario, "Realizado · Foto aprobada · " + actividad.codigo)
    return solicitud


@transaction.atomic
def cambiar_estado(usuario, pk, revision, estado, nota):
    usuario = identidad(usuario)
    solicitud = reclamar(usuario, pk, revision)
    permitidos = (Solicitud.Estado.INGRESADO, Solicitud.Estado.PENDIENTE, Solicitud.Estado.EN_PROCESO)
    if solicitud.estado not in permitidos or estado not in permitidos:
        raise ValidationError("Solo se puede cambiar el avance antes de enviar la foto para verificar.")
    solicitud.estado = estado
    if nota:
        solicitud.dependencia = nota
    solicitud.save(update_fields=["estado", "dependencia"])
    registrar_movimiento(solicitud, usuario, solicitud.get_estado_display() + (" · " + nota if nota else ""))
    return solicitud


@transaction.atomic
def reasignar(usuario, pk, revision, funcionario, item, nota):
    usuario = identidad(usuario)
    if usuario.rol != Rol.DELEGADO:
        raise PermissionDenied
    solicitud = reclamar(usuario, pk, revision)
    if solicitud.estado in (Solicitud.Estado.POR_VERIFICAR, Solicitud.Estado.REALIZADO):
        raise ValidationError("No se puede reasignar una solicitud por verificar o realizada.")
    funcionario = Usuario.objects.get(pk=funcionario.pk)
    if funcionario.delegacion_id != usuario.delegacion_id:
        raise PermissionDenied
    anterior = solicitud.funcionario.get_full_name()
    solicitud.funcionario, solicitud.item = funcionario, item
    solicitud.full_clean()
    solicitud.save(update_fields=["funcionario", "item"])
    registrar_movimiento(solicitud, usuario, f"Reasignación: {anterior} → {funcionario.get_full_name()} · {nota}")
    return solicitud
