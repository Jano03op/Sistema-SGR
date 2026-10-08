"""Altas técnicas de Django con rol explícito y validación compartida."""

from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .validadores import normalizar_correo, validar_booleanos


class GestorUsuario(BaseUserManager):
    use_in_migrations = True

    @classmethod
    def normalize_email(cls, email):
        return normalizar_correo(email)

    def _crear_usuario(self, email, password, datos):
        validar_booleanos(datos)
        if "rol" not in datos:
            raise ValidationError({"rol": "El alta requiere un rol explícito."})
        if not isinstance(password, str) or not password:
            raise ValidationError({"password": "La contraseña es obligatoria."})
        usuario = self.model(email=self.normalize_email(email), **datos)
        # Normalizar identificación antes de comparar similitud de contraseña.
        usuario.normalizar_identidad()
        validate_password(password, usuario)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_user(self, email, password=None, **extra_fields):
        validar_booleanos(extra_fields)
        for campo in ("is_staff", "is_superuser"):
            if extra_fields.get(campo, False):
                raise ValidationError({campo: "create_user no admite privilegios técnicos."})
            extra_fields.setdefault(campo, False)
        return self._crear_usuario(email, password, extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        validar_booleanos(extra_fields)
        for campo in ("is_staff", "is_superuser"):
            if extra_fields.get(campo, True) is not True:
                raise ValidationError({campo: "create_superuser requiere el valor True."})
            extra_fields.setdefault(campo, True)
        # Las banderas técnicas nunca determinan el rol del producto.
        return self._crear_usuario(email, password, extra_fields)
