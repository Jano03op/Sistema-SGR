"""Reglas puras de archivo y teléfono para Actividades."""

import os
import re

from django.core.exceptions import ValidationError

EXTENSIONES_PERMITIDAS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_BYTES = 5 * 1024 * 1024  # 5 MB


def validar_archivo_evidencia(archivo):
    extension = os.path.splitext(archivo.name or "")[1].lower()
    if extension not in EXTENSIONES_PERMITIDAS:
        raise ValidationError("Formato no permitido. Use JPG, PNG o WEBP.")
    if archivo.size > MAX_BYTES:
        raise ValidationError("El archivo supera los 5 MB.")


def validar_telefono(valor):
    if valor and not re.fullmatch(r"\+?[0-9 ]{8,15}", valor):
        raise ValidationError("Ingrese un teléfono válido.")