"""Avisos de la agenda a partir de lo que ocurre en Actividades (sin modificar esa app)."""
from django.db.models.signals import post_save
from django.dispatch import receiver

from actividades.models import Evidencia, Validacion

from .avisos import avisar
from .models import Aviso


@receiver(post_save, sender=Evidencia)
def evidencia_para_revisar(sender, instance, created, update_fields=None, **kwargs):
    """Evidencia nueva o corregida: avisa a los Delegados de la delegación."""
    corregida = (not created) and update_fields is not None and "archivo" in update_fields
    if not (created or corregida):
        return
    from .actividades import delegados_de

    actividad = instance.actividad
    avisar(
        delegados_de(actividad.funcionario.delegacion),
        f"{actividad.funcionario.get_full_name()} subió evidencia de {actividad.codigo} para validar",
        Aviso.Tipo.INFO, actividad,
    )


@receiver(post_save, sender=Validacion)
def decision_tomada(sender, instance, created, **kwargs):
    """Aprobación o rechazo: avisa al dueño de la actividad."""
    if not created:
        return
    actividad = instance.evidencia.actividad
    if instance.resultado == "aprobada":
        avisar([actividad.funcionario], f"Tu actividad {actividad.codigo} fue aprobada", Aviso.Tipo.INFO, actividad)
    else:
        avisar(
            [actividad.funcionario], f"Tu actividad {actividad.codigo} fue rechazada: {instance.observacion[:120]}",
            Aviso.Tipo.ADVERTENCIA, actividad,
        )
