"""Asignación de una inscripción a un Funcionario de la misma delegación (S6, RN-18).

El Delegado asigna y puede cambiar la asignación mientras no haya entrega
registrada. Quién asignó y cuándo se guardan en la propia inscripción, porque la
entrega posterior acredita al Funcionario asignado (RN-22, T3b).
"""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from cuentas.models import Usuario
from cuentas.validadores import Rol

from .models import Inscripcion

#: La asignación se cierra con la entrega y con la anulación (RN-18).
MENSAJE_SIN_ASIGNACION = (
    'La inscripción ya no admite cambios: no se asigna si tiene una entrega '
    'registrada o está anulada.')


def funcionarios_asignables(delegacion):
    """Único universo de destinatarios: Funcionarios activos de la delegación."""
    return Usuario.objects.filter(
        is_active=True, rol=Rol.FUNCIONARIO,
        delegacion_id=delegacion.pk).order_by('first_name', 'last_name', 'pk')


def asignar_funcionario(inscripcion, *, funcionario, actor):
    """Asigna la inscripción y registra quién y cuándo (REQ-19, CP-16).

    El actor se relee de la base: un rol distinto de Delegado o una delegación
    distinta de la de la inscripción se rechaza, aunque la vista ya lo haya
    comprobado. También se rechaza un destinatario que no sea Funcionario activo
    de la delegación y cualquier cambio posterior a una entrega registrada.
    """
    with transaction.atomic():
        actor = Usuario.objects.select_related('delegacion').get(pk=actor.pk)
        if not actor.is_active or actor.rol != Rol.DELEGADO:
            raise PermissionDenied('Solo un Delegado activo puede asignar inscripciones.')
        guardada = (Inscripcion.objects.select_related('delegacion')
                    .get(pk=inscripcion.pk))
        if actor.delegacion_id != guardada.delegacion_id:
            raise PermissionDenied('La inscripción pertenece a otra delegación.')
        if not guardada.permite_asignar():
            raise ValidationError(MENSAJE_SIN_ASIGNACION)
        elegido = funcionarios_asignables(guardada.delegacion).filter(
            pk=getattr(funcionario, 'pk', None)).first()
        if elegido is None:
            raise ValidationError(
                'Debe asignarse a un Funcionario activo de la misma delegación.')
        guardada.funcionario_asignado = elegido
        guardada.asignado_por = actor
        guardada.asignado_en = timezone.now()
        guardada.save()
        return guardada
