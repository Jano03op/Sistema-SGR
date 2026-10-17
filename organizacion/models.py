from django.db import models

from cuentas.validadores import normalizar_nombre


class CatalogoIdentidad(models.Model):
    """Nombre mínimo compartido, sin política de unicidad inventada."""

    nombre = models.CharField("nombre", max_length=150)

    class Meta:
        abstract = True

    def clean_fields(self, exclude=None):
        self.nombre = normalizar_nombre(self.nombre)
        super().clean_fields(exclude=exclude)

    def clean(self):
        self.nombre = normalizar_nombre(self.nombre)
        super().clean()

    def save(self, *, force_insert=False, force_update=False, using=None, update_fields=None):
        if update_fields is not None:
            update_fields = frozenset(update_fields)
            if not update_fields:
                return
        self.full_clean()
        return super().save(
            force_insert=force_insert, force_update=force_update,
            using=using, update_fields=update_fields,
        )

    def __str__(self):
        return self.nombre


class Delegacion(CatalogoIdentidad):
    activa = models.BooleanField(default=True)

    def desactivar(self):
        self.activa = False
        self.save(update_fields=['activa'])

    def activar(self):
        self.activa = True
        self.save(update_fields=['activa'])

    class Meta:
        verbose_name = "delegación"
        verbose_name_plural = "delegaciones"


class Cargo(CatalogoIdentidad):
    descripcion = models.TextField(blank=True)
    activo = models.BooleanField(default=True)

    def desactivar(self):
        self.activo = False
        self.save(update_fields=['activo'])

    def activar(self):
        self.activo = True
        self.save(update_fields=['activo'])

    class Meta:
        verbose_name = "cargo"
        verbose_name_plural = "cargos"
