"""Reglas de negocio de las actividades (Mis actividades, validación y El Tubo)."""
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from cuentas.validadores import Rol

from .avisos import avisar
from .models import Actividad, Aviso
from .validadores import validar_evidencia

Estado = Actividad.Estado


class ReglaDeNegocio(Exception):
    """Operación rechazada por una regla del sistema; el mensaje es para el usuario."""


def delegados_de(delegacion):
    if delegacion is None:
        return []
    return list(get_user_model().objects.filter(rol=Rol.DELEGADO, is_active=True, delegacion=delegacion))


def items_de(funcionario):
    """Ítems activos del cargo y la delegación del funcionario."""
    from indicadores.models import Item

    if funcionario.cargo_id is None or funcionario.delegacion_id is None:
        return Item.objects.none()
    return Item.objects.filter(
        activo=True, cargo_id=funcionario.cargo_id, delegacion_id=funcionario.delegacion_id
    ).order_by("nombre")


def _exigir_edicion(usuario, actividad):
    if actividad.funcionario_id != usuario.id:
        raise ReglaDeNegocio("Solo puedes modificar tus propias actividades.")
    if not actividad.activa:
        raise ReglaDeNegocio("La actividad está desactivada.")
    if actividad.bloqueada:
        raise ReglaDeNegocio("La actividad está en revisión y es de solo lectura.")


def _validar_item(funcionario, item):
    if item is None or not items_de(funcionario).filter(pk=item.pk).exists():
        raise ReglaDeNegocio("El ítem no corresponde al cargo y la delegación del funcionario.")


@transaction.atomic
def crear_actividad(creador, datos, asignado=None):
    """Un Funcionario la crea para sí (queda «En curso»); un Delegado la asigna a un
    funcionario activo de su delegación (queda «Por hacer» y el funcionario recibe un aviso)."""
    if creador.rol == Rol.DELEGADO:
        if asignado is None:
            raise ReglaDeNegocio("Selecciona el funcionario al que asignarás la actividad.")
        if asignado.rol != Rol.FUNCIONARIO or asignado.delegacion_id != creador.delegacion_id:
            raise ReglaDeNegocio("Solo puedes asignar actividades a funcionarios de tu delegación.")
        if not asignado.is_active:
            raise ReglaDeNegocio("El funcionario seleccionado está inactivo.")
        estado = Estado.POR_HACER
    elif creador.rol == Rol.FUNCIONARIO:
        asignado, estado = creador, Estado.EN_CURSO
    else:
        raise ReglaDeNegocio("Tu rol no puede registrar actividades.")
    _validar_item(asignado, datos["item"])

    actividad = Actividad.objects.create(
        funcionario=asignado, creada_por=creador, fecha=datos["fecha"], actividad=datos["actividad"],
        accion=datos.get("accion", ""), contacto=datos.get("contacto", ""), fono=datos.get("fono", ""),
        ingreso_al_tubo=bool(datos.get("tubo")), item=datos["item"], estado=estado,
    )
    if asignado.id != creador.id:
        avisar([asignado], f"{creador.get_full_name()} te asignó la actividad {actividad.codigo}", Aviso.Tipo.INFO, actividad)
    return actividad


@transaction.atomic
def editar_actividad(usuario, actividad, datos):
    _exigir_edicion(usuario, actividad)
    _validar_item(usuario, datos["item"])
    actividad.fecha = datos["fecha"]
    actividad.actividad = datos["actividad"]
    actividad.accion = datos.get("accion", "")
    actividad.contacto = datos.get("contacto", "")
    actividad.fono = datos.get("fono", "")
    actividad.ingreso_al_tubo = bool(datos.get("tubo"))
    actividad.item = datos["item"]
    if actividad.estado == Estado.POR_HACER:
        actividad.estado = Estado.EN_CURSO
    actividad.periodo = None  # se recalcula según la fecha
    actividad.save()
    return actividad


def alternar_tubo(usuario, actividad):
    _exigir_edicion(usuario, actividad)
    actividad.ingreso_al_tubo = not actividad.ingreso_al_tubo
    actividad.save(update_fields=["ingreso_al_tubo", "actualizada"])
    return actividad


def desactivar_actividad(usuario, actividad):
    _exigir_edicion(usuario, actividad)
    actividad.activa = False
    actividad.save(update_fields=["activa", "actualizada"])
    return actividad


@transaction.atomic
def subir_evidencia(usuario, actividad, archivo, nota=""):
    """Adjunta la evidencia. Si la actividad estaba «En curso» pasa a «En revisión»."""
    _exigir_edicion(usuario, actividad)
    if archivo is None:
        raise ReglaDeNegocio("Selecciona una imagen.")
    try:
        validar_evidencia(archivo)
    except Exception as exc:  # ValidationError
        raise ReglaDeNegocio(exc.messages[0] if getattr(exc, "messages", None) else str(exc))
    actividad.evidencia = archivo
    actividad.nota_evidencia = (nota or "")[:255]
    if actividad.estado == Estado.EN_CURSO:
        actividad.estado = Estado.EN_REVISION
    actividad.save()
    if actividad.estado == Estado.EN_REVISION:
        avisar(
            delegados_de(usuario.delegacion),
            f"{usuario.get_full_name()} subió evidencia de {actividad.codigo} para validar",
            Aviso.Tipo.INFO, actividad,
        )
    return actividad


def puede_revisar(revisor, actividad):
    """Solo el Delegado de la delegación del funcionario valida (acuerdo del equipo)."""
    return (
        revisor.is_active and revisor.rol == Rol.DELEGADO
        and revisor.delegacion_id == actividad.funcionario.delegacion_id
    )


@transaction.atomic
def revisar_actividad(revisor, actividad, aprobar, motivo=""):
    if not puede_revisar(revisor, actividad):
        raise ReglaDeNegocio("No tienes permiso para validar esta actividad.")
    if actividad.estado != Estado.EN_REVISION:
        raise ReglaDeNegocio("Solo se pueden validar actividades en revisión.")
    if actividad.funcionario_id == revisor.id:
        raise ReglaDeNegocio("No puedes validar tus propias actividades.")
    if aprobar:
        actividad.estado = Estado.FINALIZADO
        actividad.verificada = True
        actividad.verificada_por = revisor
        actividad.verificada_en = timezone.now()
        if motivo:
            actividad.resultado = motivo[:255]
        texto, tipo = f"Tu actividad {actividad.codigo} fue aprobada", Aviso.Tipo.INFO
    else:
        if not motivo.strip():
            raise ReglaDeNegocio("Indica el motivo del rechazo.")
        actividad.estado = Estado.EN_CURSO
        actividad.verificada = False
        actividad.verificada_por = revisor
        actividad.verificada_en = timezone.now()
        actividad.resultado = motivo[:255]
        texto, tipo = f"Tu actividad {actividad.codigo} fue rechazada: {motivo[:120]}", Aviso.Tipo.ADVERTENCIA
    actividad.save()
    avisar([actividad.funcionario], texto, tipo, actividad)
    return actividad


# ------------------------------------------------------------------ consultas
def actividades_de(usuario):
    """Funcionario: las suyas. Delegado: las suyas y las que asignó a su equipo."""
    qs = Actividad.objects.filter(activa=True).select_related("item", "funcionario")
    if usuario.rol == Rol.DELEGADO:
        qs = qs.filter(Q(funcionario=usuario) | Q(creada_por=usuario))
    else:
        qs = qs.filter(funcionario=usuario)
    return qs.order_by("funcionario_id", "numero")


def actividades_del_tubo(item=None, estado=None, funcionario=None):
    qs = Actividad.objects.filter(ingreso_al_tubo=True, activa=True).select_related("item", "funcionario")
    if item:
        qs = qs.filter(item__nombre=item)
    if estado:
        qs = qs.filter(estado=estado)
    if funcionario:
        qs = qs.filter(funcionario_id=funcionario)
    return qs.order_by("-fecha", "-id")
