"""Datos propios de la agenda: datos extra de actividades, confirmación de metas y avisos.

Se apoyan en los modelos del equipo (cuentas.Usuario, actividades.Actividad, indicadores.Periodo)
sin modificarlos: solo los referencian.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone


class DatosActividad(models.Model):
    """Lo que la agenda guarda sobre una actividad y el modelo de Actividades no tiene.

    Una actividad sin esta fila no está desactivada y no tiene nota del funcionario.
    """

    actividad = models.OneToOneField(
        "actividades.Actividad", on_delete=models.CASCADE, related_name="datos_agenda")
    # El funcionario puede desactivar una actividad suya que aún no está en revisión ni aprobada.
    desactivada = models.BooleanField(default=False)
    # Observación que el funcionario escribe al subir la evidencia (la del Delegado va en Evidencia).
    nota_evidencia = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = "datos de actividad de la agenda"
        verbose_name_plural = "datos de actividades de la agenda"

    def __str__(self):
        return f"Datos de {self.actividad_id}"


class ConfirmacionMetas(models.Model):
    """Confirmación de metas del trimestre por parte del funcionario."""

    funcionario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="confirmaciones_metas")
    periodo = models.ForeignKey("indicadores.Periodo", on_delete=models.PROTECT, related_name="confirmaciones_metas")
    confirmado_en = models.DateTimeField(default=timezone.now)
    # Pauta tal como estaba al confirmar: [{"item", "peso", "objetivo"}].
    pauta = models.JSONField(default=list)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["funcionario", "periodo"], name="agenda_confirmacion_unica"),
        ]

    def __str__(self):
        return f"{self.funcionario} / {self.periodo}"


class Aviso(models.Model):
    class Tipo(models.TextChoices):
        ADVERTENCIA = "warning", "Advertencia"
        INFO = "info", "Información"
        ALERTA = "danger", "Alerta"

    destinatario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="avisos_agenda")
    mensaje = models.CharField(max_length=255)
    tipo = models.CharField(max_length=10, choices=Tipo.choices, default=Tipo.INFO)
    creado = models.DateTimeField(default=timezone.now)
    leido = models.BooleanField(default=False)
    actividad = models.ForeignKey(
        "actividades.Actividad", on_delete=models.SET_NULL, null=True, blank=True, related_name="avisos_agenda")

    class Meta:
        ordering = ["-creado", "-id"]
        indexes = [models.Index(fields=["destinatario", "leido", "creado"], name="agenda_aviso_dest_idx")]

    def __str__(self):
        return f"{self.destinatario}: {self.mensaje[:40]}"
