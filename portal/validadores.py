"""Validación de archivos de evidencia (tipo y tamaño)."""
import os

from django.core.exceptions import ValidationError

EXTENSIONES_PERMITIDAS = {".jpg", ".jpeg", ".png", ".webp"}


def validar_evidencia(archivo):
    from .models import ParametroSistema

    extension = os.path.splitext(archivo.name)[1].lower()
    if extension not in EXTENSIONES_PERMITIDAS:
        raise ValidationError("Formato no permitido. Usa una imagen JPG, PNG o WEBP.")
    limite_mb = ParametroSistema.entero("max_evidencia_mb", 5)
    if archivo.size > limite_mb * 1024 * 1024:
        raise ValidationError(f"La imagen supera el máximo de {limite_mb} MB.")
