"""Datos propios de la agenda: confirmación de metas, avisos, parámetros y datos extra de actividades.

Se apoyan en los modelos del equipo: cuentas.Usuario (rol, delegación, cargo) e
indicadores.Item / Periodo / MetaItem (pauta de cada cargo por delegación).
"""
from django.conf import settings
from django.db import models
from django.utils import timezone


class DatosActividad(models.Model):
    """Datos de la agenda sobre una actividad del equipo (actividades.Actividad).

    Guarda lo que el modelo de Actividades no tiene: quién la asignó (Delegado),
    si el funcionario ya la comenzó («Por hacer») y si fue desactivada.
    Una actividad sin esta fila se comporta como creada y comenzada por su dueño.
    """

    actividad = models.OneToOneField(
        "actividades.Actividad", on_delete=models.CASCADE, related_name="datos_agenda"
    )
    creada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    iniciada = models.BooleanField(default=True)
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
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="confirmaciones_metas"
    )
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
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="avisos_agenda"
    )
    mensaje = models.CharField(max_length=255)
    tipo = models.CharField(max_length=10, choices=Tipo.choices, default=Tipo.INFO)
    creado = models.DateTimeField(default=timezone.now)
    leido = models.BooleanField(default=False)
    actividad = models.ForeignKey(
        "actividades.Actividad", on_delete=models.SET_NULL, null=True, blank=True, related_name="avisos_agenda"
    )

    class Meta:
        ordering = ["-creado", "-id"]
        indexes = [models.Index(fields=["destinatario", "leido", "creado"], name="agenda_aviso_dest_idx")]

    def __str__(self):
        return f"{self.destinatario}: {self.mensaje[:40]}"


class ParametroSistema(models.Model):
    VALORES = {
        "umbral_referencia": ("80", "% de cumplimiento de referencia (semáforo verde)"),
        "umbral_ambar": ("60", "% mínimo del semáforo ámbar"),
    }

    clave = models.CharField(max_length=64, unique=True)
    valor = models.CharField(max_length=255)
    descripcion = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["clave"]
        verbose_name = "parámetro del sistema"
        verbose_name_plural = "parámetros del sistema"

    @classmethod
    def obtener(cls, clave, defecto=None):
        fila = cls.objects.filter(clave=clave).values_list("valor", flat=True).first()
        if fila is not None:
            return fila
        if clave in cls.VALORES:
            return cls.VALORES[clave][0]
        return defecto

    @classmethod
    def entero(cls, clave, defecto=0):
        try:
            return int(cls.obtener(clave, defecto))
        except (TypeError, ValueError):
            return defecto

    def __str__(self):
        return f"{self.clave} = {self.valor}"
