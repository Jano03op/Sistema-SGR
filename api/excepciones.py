"""Errores de la API siempre en JSON, con un mensaje claro y sin detalles internos."""
import logging

from django.core.exceptions import ValidationError as ValidationErrorDjango
from django.db import IntegrityError
from django.db.models import ProtectedError, RestrictedError
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler, set_rollback

registro = logging.getLogger(__name__)

MENSAJES = {
    400: 'Los datos enviados no son válidos.',
    401: 'No autenticado: credenciales incorrectas o token ausente, vencido o inválido.',
    403: 'Su perfil no tiene permiso para esta operación.',
    404: 'El recurso solicitado no existe.',
    405: 'Método no permitido en este recurso.',
    409: 'La operación entra en conflicto con el estado actual de los datos.',
    415: 'Formato de contenido no soportado.',
    429: 'Demasiadas solicitudes; espere un momento antes de reintentar.',
}


class Conflicto(APIException):
    """409: la petición es válida, pero el estado actual del registro no la permite."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = 'La operación no se puede hacer en el estado actual del registro.'


def _detalle_django(error):
    """Las reglas de los modelos (clean, full_clean) se devuelven por campo."""
    if hasattr(error, 'error_dict'):
        return {campo: [str(m) for m in mensajes] for campo, mensajes in error.message_dict.items()}
    return {'non_field_errors': list(error.messages)}


def _respuesta(codigo, detalle=None):
    if codigo >= 400:
        set_rollback()
    cuerpo = {'error': MENSAJES.get(codigo, 'No se pudo completar la solicitud.'), 'codigo': codigo}
    if detalle is not None:
        cuerpo['detalle'] = detalle
    return Response(cuerpo, status=codigo)


def manejar_errores(exc, context):
    # Reglas de negocio del dominio: se reutilizan tal cual y se informan como 400.
    if isinstance(exc, ValidationErrorDjango):
        return _respuesta(status.HTTP_400_BAD_REQUEST, _detalle_django(exc))
    if isinstance(exc, (ProtectedError, RestrictedError)):
        return _respuesta(status.HTTP_409_CONFLICT, {
            'non_field_errors': ['El registro tiene datos asociados y no se puede eliminar.']})
    if isinstance(exc, IntegrityError):
        registro.warning('Conflicto de integridad en la API: %s', exc)
        return _respuesta(status.HTTP_409_CONFLICT, {
            'non_field_errors': ['Los datos chocan con un registro existente.']})

    respuesta = exception_handler(exc, context)
    if respuesta is None:
        # Error no previsto: se registra en el servidor y al cliente solo se le da un mensaje genérico.
        registro.exception('Error no controlado en la API')
        return _respuesta(status.HTTP_500_INTERNAL_SERVER_ERROR)
    codigo = respuesta.status_code
    detalle = respuesta.data if codigo in (400, 401, 403, 409) else None
    if codigo == 403 and isinstance(detalle, dict) and 'detail' in detalle:
        detalle = {'detail': str(detalle['detail'])}
    nueva = _respuesta(codigo, detalle)
    # Conservar encabezados útiles (WWW-Authenticate, Retry-After, Allow).
    for encabezado, valor in respuesta.items():
        nueva[encabezado] = valor
    return nueva
