"""Límite de intentos fallidos de acceso (ISO/IEC 27002:2022, control 8.5).

Tras MAX_INTENTOS fallos seguidos para el mismo correo desde el mismo origen,
el acceso queda suspendido BLOQUEO_SEGUNDOS. Un ingreso correcto limpia el contador.
Se usa la caché de Django: en producción con varios workers debe ser compartida
(DatabaseCache o Redis), no LocMemCache.
"""
import hashlib
import logging

from django.conf import settings
from django.core.cache import cache

registro = logging.getLogger("sgr.seguridad")

MAX_INTENTOS = getattr(settings, "SGR_LOGIN_MAX_INTENTOS", 5)
BLOQUEO_SEGUNDOS = getattr(settings, "SGR_LOGIN_BLOQUEO_SEGUNDOS", 15 * 60)


def _clave(request, correo):
    origen = request.META.get("REMOTE_ADDR", "")
    huella = hashlib.sha256(f"{(correo or '').strip().lower()}|{origen}".encode()).hexdigest()
    return f"sgr:login-fallido:{huella}"


def esta_bloqueado(request, correo):
    return cache.get(_clave(request, correo), 0) >= MAX_INTENTOS


def registrar_fallo(request, correo):
    clave = _clave(request, correo)
    # get + set con plazo explícito: cache.incr() de DatabaseCache reinicia el plazo
    # al TIMEOUT por defecto (300 s) y el bloqueo duraría 5 minutos en vez de 15.
    intentos = cache.get(clave, 0) + 1
    cache.set(clave, intentos, BLOQUEO_SEGUNDOS)
    registro.warning("Acceso fallido %s/%s desde %s", intentos, MAX_INTENTOS,
                     request.META.get("REMOTE_ADDR", "?"))
    return intentos


def limpiar(request, correo):
    cache.delete(_clave(request, correo))
