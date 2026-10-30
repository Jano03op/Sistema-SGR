"""Casos de uso nuevos sobre el único dominio canónico de actividades."""
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from cuentas.models import Usuario
from cuentas.validadores import Rol
from .models import Evidencia
from .selectores import funcionarios_asignables, items_asignables


@transaction.atomic
def asignar_actividad(delegado, actividad):
    # No confiar en instancias de identidad ni catálogos retenidas por el cliente.
    delegado = Usuario.objects.get(pk=delegado.pk)
    if not delegado.is_active or delegado.rol != Rol.DELEGADO:
        raise PermissionDenied("Solo un Delegado activo puede asignar actividades.")
    funcionario = funcionarios_asignables(delegado).filter(pk=actividad.funcionario_id).first()
    if funcionario is None:
        raise ValidationError("El destinatario debe ser un Funcionario activo de su delegación.")
    item = items_asignables(delegado).filter(pk=actividad.item_id).first()
    if item is None:
        raise ValidationError("El ítem debe estar activo y pertenecer a su delegación.")
    actividad.funcionario = funcionario
    actividad.item = item
    actividad.asignada_por = delegado
    from .calendario import validar_carga_original
    from .cupos import admitir
    # Coerción de fecha y validación canónicas antes de comparar o reclamar cupo.
    actividad.full_clean()
    validar_carga_original(actividad.fecha)
    with admitir(funcionario.pk):
        actividad.save()  # Compatibilidad de cargo, período y código: contrato existente.
        return actividad


@transaction.atomic
def entregar_evidencia(funcionario, actividad, archivo, *, tipo_declarado=None, beneficiario_declarado=None):
    funcionario = Usuario.objects.get(pk=funcionario.pk)
    if (not funcionario.is_active or funcionario.rol != Rol.FUNCIONARIO
            or funcionario.pk != actividad.funcionario_id):
        raise PermissionDenied("Solo el dueño activo puede entregar la evidencia.")
    if Evidencia.objects.filter(actividad=actividad).exists():
        raise ValidationError("Esta actividad no admite una entrega inicial.")
    evidencia = Evidencia(actividad=actividad, archivo=archivo)
    evidencia._verificar_periodo_abierto()
    if tipo_declarado is not None and beneficiario_declarado is not None:
        actividad.tipo_declarado = tipo_declarado
        actividad.beneficiario_declarado = beneficiario_declarado
        actividad._actor_cambio = funcionario
        actividad.save(update_fields=['tipo_declarado', 'beneficiario_declarado'])
    evidencia.save()  # Incluye validación canónica de imágenes; siempre pendiente.
    return evidencia
