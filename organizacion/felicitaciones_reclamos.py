"""Autorización y escritura de registros informativos de delegación."""
from django.core.exceptions import PermissionDenied, ValidationError

from cuentas.grupos import tiene_capacidad
from cuentas.models import Usuario
from cuentas.servicios import _identidad_serializada
from cuentas.validadores import Rol
from .models import Delegacion, FelicitacionReclamo

CAMPOS = frozenset(('tipo', 'fecha', 'asunto', 'descripcion', 'procedencia'))


def actor_vigente(actor, *, escritura=False, bloqueo=False):
    if not actor.is_authenticated or not actor.pk:
        raise PermissionDenied('La cuenta no está autorizada.')
    vigente = Usuario.objects.filter(pk=actor.pk).first()
    capacidad = 'felicitaciones_creacion' if escritura else 'felicitaciones_lectura'
    if not vigente or not tiene_capacidad(vigente, capacidad):
        raise PermissionDenied('El perfil no tiene permiso para esta operación.')
    if escritura and vigente.rol != Rol.DELEGADO:
        raise PermissionDenied('El perfil no tiene permiso para esta operación.')
    if vigente.rol in (Rol.DELEGADO, Rol.FUNCIONARIO):
        delegaciones = Delegacion.objects.select_for_update() if bloqueo else Delegacion.objects
        if not delegaciones.filter(pk=vigente.delegacion_id, activa=True).exists():
            raise PermissionDenied('La delegación no está activa.')
    return vigente


def registros_visibles(actor):
    consulta = FelicitacionReclamo.objects.select_related('delegacion', 'creado_por')
    if actor.rol in (Rol.DELEGADO, Rol.FUNCIONARIO):
        consulta = consulta.filter(delegacion_id=actor.delegacion_id)
    return consulta


def crear(actor, datos):
    if set(datos) != CAMPOS:
        raise ValidationError('Se enviaron campos no permitidos.')
    with _identidad_serializada(actor) as vigente:
        vigente = actor_vigente(vigente, escritura=True, bloqueo=True)
        registro = FelicitacionReclamo(**datos, delegacion_id=vigente.delegacion_id, creado_por=vigente)
        registro.full_clean()
        registro.save()
        return registro
