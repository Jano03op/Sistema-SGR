"""Datos propios del portal: actividades, compromiso trimestral, avisos y parámetros.

Se apoyan en los modelos del equipo: cuentas.Usuario (rol, delegación, cargo) e
indicadores.Item / Periodo / MetaItem (pauta de cada cargo por delegación).
"""
import os

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from .validadores import validar_evidencia


def ruta_evidencia(instancia, nombre_archivo):
    extension = os.path.splitext(nombre_archivo)[1].lower()
    return f"evidencias/{instancia.codigo}{extension}"


class SecuenciaCodigo(models.Model):
    """Contador anual para generar códigos SGR-AAAA-NNN sin repetirlos."""

    anio = models.PositiveIntegerField(primary_key=True)
    ultimo = models.PositiveIntegerField(default=0)

    @classmethod
    def siguiente_codigo(cls, anio=None):
        anio = anio or timezone.localdate().year
        with transaction.atomic():
            fila, _ = cls.objects.select_for_update().get_or_create(anio=anio, defaults={"ultimo": 0})
            fila.ultimo += 1
            fila.save(update_fields=["ultimo"])
        return f"SGR-{anio}-{fila.ultimo:03d}"


class Actividad(models.Model):
    class Estado(models.TextChoices):
        POR_HACER = "Por hacer", "Por hacer"
        EN_CURSO = "En curso", "En curso"
        EN_REVISION = "En revisión", "En revisión"
        FINALIZADO = "Finalizado", "Finalizado"

    funcionario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="actividades_portal"
    )
    creada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="actividades_creadas_portal"
    )
    numero = models.PositiveIntegerField(editable=False)
    fecha = models.DateField(default=timezone.localdate)
    actividad = models.CharField("actividad / solicitud / problema", max_length=255)
    accion = models.CharField("acción tomada", max_length=255, blank=True)
    contacto = models.CharField(max_length=150, blank=True)
    fono = models.CharField(max_length=30, blank=True)
    ingreso_al_tubo = models.BooleanField("ingreso al tubo", default=False)
    item = models.ForeignKey("indicadores.Item", on_delete=models.PROTECT, related_name="actividades_portal")
    periodo = models.ForeignKey(
        "indicadores.Periodo", on_delete=models.PROTECT, null=True, blank=True,
        related_name="actividades_portal",
    )
    codigo = models.CharField(max_length=20, unique=True, editable=False)
    evidencia = models.FileField(upload_to=ruta_evidencia, null=True, blank=True, validators=[validar_evidencia])
    nota_evidencia = models.CharField(max_length=255, blank=True)
    verificada = models.BooleanField("verificador válido", default=False)
    verificada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    verificada_en = models.DateTimeField(null=True, blank=True)
    resultado = models.CharField(max_length=255, blank=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.POR_HACER)
    activa = models.BooleanField(default=True)
    creada = models.DateTimeField(auto_now_add=True)
    actualizada = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["funcionario_id", "numero"]
        verbose_name = "actividad"
        verbose_name_plural = "actividades"
        constraints = [
            models.UniqueConstraint(fields=["funcionario", "numero"], name="portal_actividad_numero_unico"),
        ]
        indexes = [
            models.Index(fields=["funcionario", "periodo", "estado"], name="portal_act_fun_per_est"),
            models.Index(fields=["item", "periodo", "estado"], name="portal_act_item_per_est"),
            models.Index(fields=["ingreso_al_tubo", "activa", "estado"], name="portal_act_tubo_est"),
        ]

    @property
    def bloqueada(self):
        """En revisión queda de solo lectura para su dueño."""
        return self.estado == self.Estado.EN_REVISION

    @classmethod
    def aprobadas_de(cls, funcionario, item, periodo):
        """Contrato con la calculadora: actividades activas, finalizadas y verificadas."""
        return cls.objects.filter(
            funcionario=funcionario, item=item, periodo=periodo,
            activa=True, estado=cls.Estado.FINALIZADO, verificada=True,
        )

    def save(self, *args, **kwargs):
        if not self.numero:
            ultimo = (
                Actividad.objects.filter(funcionario_id=self.funcionario_id)
                .aggregate(m=models.Max("numero"))["m"] or 0
            )
            self.numero = ultimo + 1
        if not self.codigo:
            self.codigo = SecuenciaCodigo.siguiente_codigo()
        if self.periodo_id is None and self.fecha:
            from indicadores.models import Periodo

            self.periodo = Periodo.objects.filter(
                fecha_inicio__lte=self.fecha, fecha_fin__gte=self.fecha
            ).first()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.codigo} - {self.actividad}"


class CompromisoTrimestral(models.Model):
    """Confirmación de metas del trimestre por parte del funcionario."""

    funcionario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="compromisos_portal"
    )
    periodo = models.ForeignKey("indicadores.Periodo", on_delete=models.PROTECT, related_name="compromisos_portal")
    confirmado_en = models.DateTimeField(default=timezone.now)
    # Pauta tal como estaba al confirmar: [{"item", "peso", "objetivo"}].
    pauta = models.JSONField(default=list)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["funcionario", "periodo"], name="portal_compromiso_unico"),
        ]

    def __str__(self):
        return f"{self.funcionario} / {self.periodo}"


class Aviso(models.Model):
    class Tipo(models.TextChoices):
        ADVERTENCIA = "warning", "Advertencia"
        INFO = "info", "Información"
        ALERTA = "danger", "Alerta"

    destinatario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="avisos_portal"
    )
    mensaje = models.CharField(max_length=255)
    tipo = models.CharField(max_length=10, choices=Tipo.choices, default=Tipo.INFO)
    creado = models.DateTimeField(default=timezone.now)
    leido = models.BooleanField(default=False)
    actividad = models.ForeignKey(Actividad, on_delete=models.SET_NULL, null=True, blank=True, related_name="avisos")

    class Meta:
        ordering = ["-creado", "-id"]
        indexes = [models.Index(fields=["destinatario", "leido", "creado"], name="portal_aviso_dest_idx")]

    def __str__(self):
        return f"{self.destinatario}: {self.mensaje[:40]}"


class ParametroSistema(models.Model):
    VALORES = {
        "umbral_referencia": ("80", "% de cumplimiento de referencia (semáforo verde)"),
        "umbral_ambar": ("60", "% mínimo del semáforo ámbar"),
        "max_evidencia_mb": ("5", "Tamaño máximo de una evidencia (MB)"),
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
