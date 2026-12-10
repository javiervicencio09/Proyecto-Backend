import logging
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)

MENSAJES_HTTP_POR_DEFECTO = {
    status.HTTP_400_BAD_REQUEST: 'Solicitud inválida. Verifica los campos y formatos enviados.',
    status.HTTP_401_UNAUTHORIZED: (
        'No autenticado. Debes proporcionar un Access Token JWT válido '
        'en el encabezado Authorization: Bearer <token>.'
    ),
    status.HTTP_403_FORBIDDEN: (
        'Acceso denegado. Tu perfil de usuario no tiene permisos suficientes para esta acción.'
    ),
    status.HTTP_404_NOT_FOUND: 'El recurso solicitado no existe o no se encuentra disponible.',
    status.HTTP_405_METHOD_NOT_ALLOWED: 'Método HTTP no permitido en este endpoint.',
    status.HTTP_429_TOO_MANY_REQUESTS: (
        'Se ha excedido el límite de peticiones permitidas por minuto. Intenta nuevamente más tarde.'
    ),
}


def custom_exception_handler(exc, context):
    """
    Manejador centralizado de excepciones para DRF.
    Garantiza respuestas JSON consistentes con códigos HTTP apropiados
    y evita exponer trazas internas o detalles sensibles del servidor (CWE-209).
    """
    if isinstance(exc, DjangoValidationError):
        detalles = exc.message_dict if hasattr(exc, 'message_dict') else {'non_field_errors': exc.messages}
        return Response(
            {
                'error': True,
                'codigo_http': status.HTTP_400_BAD_REQUEST,
                'mensaje': MENSAJES_HTTP_POR_DEFECTO[status.HTTP_400_BAD_REQUEST],
                'detalles': detalles,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    response = exception_handler(exc, context)

    if response is not None:
        codigo = response.status_code
        datos_originales = response.data
        mensaje = MENSAJES_HTTP_POR_DEFECTO.get(codigo, 'La solicitud no pudo ser procesada.')

        if isinstance(datos_originales, dict) and 'detail' in datos_originales:
            detalle_texto = str(datos_originales['detail'])
            if codigo in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN):
                mensaje = f"{mensaje} ({detalle_texto})"

        response.data = {
            'error': True,
            'codigo_http': codigo,
            'mensaje': mensaje,
            'detalles': datos_originales,
        }
        return response

    # Captura segura de errores 500 no controlados sin filtrar stacktraces al cliente
    vista = context.get('view')
    logger.exception("Error interno no controlado en vista API %s: %s", vista, exc)
    return Response(
        {
            'error': True,
            'codigo_http': status.HTTP_500_INTERNAL_SERVER_ERROR,
            'mensaje': 'Error interno del servidor. La operación fue cancelada de forma segura.',
            'detalles': {'detail': 'Contacte al administrador si el problema persiste.'},
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
