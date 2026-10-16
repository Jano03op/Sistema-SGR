"""Actividades registradas por los funcionarios."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction

from cuentas.validadores import Rol
from indicadores.models import Periodo

from .validadores import validar_telefono


class Actividad(models.Model):
    funcionario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="actividades")
    item = models.ForeignKey(
        "indicadores.Item", on_delete=models.PROTECT, related_name="actividades")
    fecha = models.DateField()
    descripcion = models.TextField()
    accion = models.TextField(blank=True)
    contacto = models.CharField(max_length=150, blank=True)
    telefono = models.CharField(max_length=20, blank=True, validators=[validar_telefono])
    ingresa_agenda = models.BooleanField(default=False)
    codigo = models.CharField(max_length=20, unique=True, editable=False, blank=True)
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "actividad"
        verbose_name_plural = "actividades"

    def __str__(self):
        return self.codigo or "Actividad sin código"

    def clean(self):
        errores = {}
        if not (self.descripcion or "").strip():
            errores["descripcion"] = "La descripción es obligatoria."

        if self.funcionario_id:
            funcionario = self.funcionario
            if funcionario.rol != Rol.FUNCIONARIO:
                errores["funcionario"] = "Solo un Funcionario registra actividades."
            elif self.item_id:
                if not self.item.activo:
                    errores["item"] = "El ítem está inactivo."
                elif (self.item.cargo_id != funcionario.cargo_id
                      or self.item.delegacion_id != funcionario.delegacion_id):
                    errores["item"] = "El ítem no corresponde al cargo y delegación del funcionario."

        if self.fecha and not Periodo.objects.filter(
                abierto=True, fecha_inicio__lte=self.fecha, fecha_fin__gte=self.fecha).exists():
            errores["fecha"] = "La fecha debe caer dentro de un período abierto."

        if errores:
            raise ValidationError(errores)

    def save(self, *args, **kwargs):
        self.full_clean()
        with transaction.atomic():
            if self.pk:
                # El código se fijó al crear: cualquier cambio posterior se rechaza.
                if Actividad.objects.filter(pk=self.pk).exclude(codigo=self.codigo).exists():
                    raise ValidationError({"codigo": "El código no se puede modificar."})
                return super().save(*args, **kwargs)
            super().save(*args, **kwargs)
            # El código usa el id, que solo existe después de la primera escritura.
            self.codigo = f"ACT-{self.fecha.year}-{self.pk:06d}"
            super().save(update_fields=["codigo"])