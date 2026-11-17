"""Errores de la API siempre en JSON, con un mensaje claro y sin detalles internos."""
import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

registro = logging.getLogger(__name__)

MENSAJES = {
    400: 'Los datos enviados no son válidos.',
    401: 'No autenticado: credenciales incorrectas o token ausente, vencido o inválido.',
    403: 'Su perfil no tiene permiso para esta operación.',
    404: 'El recurso solicitado no existe.',
    405: 'Método no permitido en este recurso.',
}


def manejar_errores(exc, context):
    respuesta = exception_handler(exc, context)
    if respuesta is None:
        # Error no previsto: se registra en el servidor y al cliente solo se le da un mensaje genérico.
        registro.exception('Error no controlado en la API')
        return Response(
            {'error': 'Error interno del servidor.', 'codigo': 500},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    codigo = respuesta.status_code
    cuerpo = {'error': MENSAJES.get(codigo, 'No se pudo completar la solicitud.'), 'codigo': codigo}
    if codigo in (400, 401):
        cuerpo['detalle'] = respuesta.data
    respuesta.data = cuerpo
    return respuesta
