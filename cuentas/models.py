from django.contrib.auth.models import AbstractUser
from django.db import models, router
from django.db.models.functions import Lower

from .gestores import GestorUsuario
from .validadores import Rol, normalizar_correo, normalizar_nombre, validar_asignaciones


class Usuario(AbstractUser):
    """Identidad por correo; el rol no sustituye la autorización por operación."""

    username = None
    email = models.EmailField("correo", max_length=254, unique=True)
    first_name = models.CharField("nombres", max_length=150)
    last_name = models.CharField("apellidos", max_length=150)
    rol = models.CharField("rol", max_length=11, choices=Rol.choices)
    delegacion = models.ForeignKey(
        "organizacion.Delegacion", on_delete=models.PROTECT,
        null=True, blank=True, related_name="usuarios",
    )
    cargo = models.ForeignKey(
        "organizacion.Cargo", on_delete=models.PROTECT,
        null=True, blank=True, related_name="usuarios",
    )

    objects = GestorUsuario()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name", "rol"]

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"
        constraints = [
            models.UniqueConstraint(
                Lower("email"), name="usuario_correo_minusculas_unico",
                violation_error_message="Ya existe una cuenta con ese correo.",
            ),
            models.CheckConstraint(
                condition=models.Q(rol__in=Rol.values), name="usuario_rol_valido",
                violation_error_message="El rol debe pertenecer al contrato de identidad.",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(rol__in=[Rol.DELEGADO, Rol.FUNCIONARIO])
                    | models.Q(delegacion__isnull=False)
                ),
                name="usuario_delegacion_segun_rol",
                violation_error_message="Este rol requiere una delegación.",
            ),
            models.CheckConstraint(
                condition=~models.Q(rol=Rol.FUNCIONARIO) | models.Q(cargo__isnull=False),
                name="usuario_cargo_segun_rol",
                violation_error_message="El rol Funcionario requiere un cargo.",
            ),
        ]

    def normalizar_identidad(self):
        self.email = normalizar_correo(self.email)
        self.first_name = normalizar_nombre(self.first_name, "first_name")
        self.last_name = normalizar_nombre(self.last_name, "last_name")

    def clean_fields(self, exclude=None):
        # La canonicalización debe preceder a EmailField y a las comprobaciones únicas.
        self.normalizar_identidad()
        super().clean_fields(exclude=exclude)

    def clean(self):
        self.normalizar_identidad()
        super().clean()
        validar_asignaciones(self.rol, self.delegacion_id, self.cargo_id)

    def save(self, *, force_insert=False, force_update=False, using=None, update_fields=None):
        using = using or router.db_for_write(type(self), instance=self)
        candidato = self
        if update_fields is not None:
            update_fields = frozenset(update_fields)
            if not update_fields:
                return
            # Validar el estado persistible, no cambios en memoria que quedan excluidos.
            candidato = type(self)._base_manager.using(using).get(pk=self.pk)
            for campo in self._meta.concrete_fields:
                if campo.name in update_fields or campo.attname in update_fields:
                    setattr(candidato, campo.attname, getattr(self, campo.attname))
        candidato.full_clean()
        if candidato is not self:
            for campo in self._meta.concrete_fields:
                if campo.name in update_fields or campo.attname in update_fields:
                    setattr(self, campo.attname, getattr(candidato, campo.attname))
        return super().save(
            force_insert=force_insert, force_update=force_update,
            using=using, update_fields=update_fields,
        )

    def __str__(self):
        return self.email
