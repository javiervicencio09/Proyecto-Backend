from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, inline_serializer
from rest_framework import serializers


# ==============================================================================
# ESQUEMAS REUTILIZABLES DE RESPUESTA (ERRORES Y ELIMINACIÓN JSON)
# ==============================================================================

RespuestaErrorJSONSerializer = inline_serializer(
    name='RespuestaErrorJSON',
    fields={
        'error': serializers.BooleanField(default=True),
        'codigo_http': serializers.IntegerField(),
        'mensaje': serializers.CharField(),
        'detalles': serializers.DictField(),
    },
)

RespuestaEliminacionJSONSerializer = inline_serializer(
    name='RespuestaEliminacionJSON',
    fields={
        'error': serializers.BooleanField(default=False),
        'codigo_http': serializers.IntegerField(default=200),
        'mensaje': serializers.CharField(),
        'id_eliminado': serializers.IntegerField(),
    },
)


# ==============================================================================
# PARÁMETROS DE CONSULTA (QUERY PARAMS)
# ==============================================================================

PARAMETROS_FILTRO_ZONAS = [
    OpenApiParameter(
        name='q',
        type=OpenApiTypes.STR,
        location=OpenApiParameter.QUERY,
        required=False,
        description='Búsqueda parcial por nombre o atributo destacado de la zona.',
    ),
    OpenApiParameter(
        name='demanda',
        type=OpenApiTypes.STR,
        location=OpenApiParameter.QUERY,
        required=False,
        enum=['Alta', 'Media', 'Baja'],
        description='Filtrar zonas por nivel de demanda inmobiliaria.',
    ),
]

PARAMETROS_FILTRO_PROPIEDADES = [
    OpenApiParameter(
        name='q',
        type=OpenApiTypes.STR,
        location=OpenApiParameter.QUERY,
        required=False,
        description='Búsqueda por texto en título o descripción de la propiedad.',
    ),
    OpenApiParameter(
        name='tipo',
        type=OpenApiTypes.STR,
        location=OpenApiParameter.QUERY,
        required=False,
        enum=['Casa', 'Departamento', 'Terreno / Parcela', 'Oficina / Comercial'],
        description='Filtrar por tipo de inmueble.',
    ),
    OpenApiParameter(
        name='zona',
        type=OpenApiTypes.INT,
        location=OpenApiParameter.QUERY,
        required=False,
        description='Filtrar propiedades pertenecientes al ID de una zona específica.',
    ),
]

PARAMETROS_FILTRO_VISITAS = [
    OpenApiParameter(
        name='q',
        type=OpenApiParameter.QUERY if False else OpenApiTypes.STR,
        location=OpenApiParameter.QUERY,
        required=False,
        description='Búsqueda por nombre del cliente o título de la propiedad (y correo si es Administrador).',
    ),
    OpenApiParameter(
        name='estado',
        type=OpenApiTypes.STR,
        location=OpenApiParameter.QUERY,
        required=False,
        enum=['Pendiente', 'Confirmada', 'Realizada', 'Cancelada'],
        description='Filtrar reservas de visitas según su estado operacional.',
    ),
    OpenApiParameter(
        name='propiedad',
        type=OpenApiTypes.INT,
        location=OpenApiParameter.QUERY,
        required=False,
        description='Filtrar visitas asociadas al ID de una propiedad.',
    ),
]

PARAMETROS_FILTRO_USUARIOS = [
    OpenApiParameter(
        name='q',
        type=OpenApiTypes.STR,
        location=OpenApiParameter.QUERY,
        required=False,
        description='Buscar usuarios por username, correo, nombre o apellido.',
    ),
]


# ==============================================================================
# EJEMPLOS JSON PARA SWAGGER UI
# ==============================================================================

EJEMPLOS_LOGIN_JWT = [
    OpenApiExample(
        'Credenciales Perfil Administrador',
        summary='Inicio de sesión como Administrador (acceso total y datos sensibles)',
        value={'username': 'admin_demo', 'password': 'admin123'},
        request_only=True,
    ),
    OpenApiExample(
        'Credenciales Perfil Supervisor',
        summary='Inicio de sesión como Supervisor (gestión operativa sin datos sensibles)',
        value={'username': 'supervisor_demo', 'password': 'super123'},
        request_only=True,
    ),
    OpenApiExample(
        'Credenciales Perfil Usuario Operativo',
        summary='Inicio de sesión como Operador Administrativo (solo campos públicos/operacionales)',
        value={'username': 'operativo_demo', 'password': 'oper123'},
        request_only=True,
    ),
    OpenApiExample(
        'Respuesta Exitosa de Tokens JWT',
        value={
            'refresh': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.ejemplo_refresh_token',
            'access': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.ejemplo_access_token',
        },
        response_only=True,
        status_codes=['200'],
    ),
]

EJEMPLOS_ZONA = [
    OpenApiExample(
        'Ejemplo Registro Zona',
        value={
            'nombre': 'Avenida del Mar, La Serena',
            'destacado': 'Primera línea costera con alta plusvalía turística y residencial',
            'nivel_demanda': 'Alta',
        },
        request_only=True,
    ),
    OpenApiExample(
        'Ejemplo Respuesta Zona',
        value={
            'id': 1,
            'nombre': 'Avenida del Mar, La Serena',
            'destacado': 'Primera línea costera con alta plusvalía turística y residencial',
            'nivel_demanda': 'Alta',
            'total_propiedades': 4,
        },
        response_only=True,
        status_codes=['200', '201'],
    ),
]

EJEMPLOS_PROPIEDAD = [
    OpenApiExample(
        'Solicitud Propiedad (Estándar)',
        summary='Datos operacionales de una propiedad',
        value={
            'titulo': 'Departamento Vista Panorámica Avenida del Mar',
            'tipo': 'Departamento',
            'precio': '4.850 UF',
            'habitaciones': 3,
            'banos': 2,
            'descripcion': 'Amplio departamento en piso 8 con terraza frente al mar y estacionamiento.',
            'zona': 1,
        },
        request_only=True,
    ),
    OpenApiExample(
        'Respuesta Perfil Administrador (con datos financieros)',
        summary='Incluye campo sensible comision_agencia',
        value={
            'id': 10,
            'titulo': 'Departamento Vista Panorámica Avenida del Mar',
            'tipo': 'Departamento',
            'precio': '4.850 UF',
            'habitaciones': 3,
            'banos': 2,
            'descripcion': 'Amplio departamento en piso 8 con terraza frente al mar y estacionamiento.',
            'zona': 1,
            'zona_nombre': 'Avenida del Mar, La Serena',
            'comision_agencia': '2.50',
        },
        response_only=True,
        status_codes=['200', '201'],
    ),
    OpenApiExample(
        'Respuesta Perfil Usuario (sin datos financieros)',
        summary='Oculta automáticamente comision_agencia',
        value={
            'id': 10,
            'titulo': 'Departamento Vista Panorámica Avenida del Mar',
            'tipo': 'Departamento',
            'precio': '4.850 UF',
            'habitaciones': 3,
            'banos': 2,
            'descripcion': 'Amplio departamento en piso 8 con terraza frente al mar y estacionamiento.',
            'zona': 1,
            'zona_nombre': 'Avenida del Mar, La Serena',
        },
        response_only=True,
        status_codes=['200', '201'],
    ),
]

EJEMPLOS_VISITA = [
    OpenApiExample(
        'Agendar Nueva Reserva de Visita',
        value={
            'propiedad': 1,
            'cliente_nombre': 'Camila Rojas Fuentes',
            'cliente_email': 'camila.rojas@correo.cl',
            'cliente_telefono': '+56 9 8765 4321',
            'fecha_visita': '2027-03-15',
            'hora_visita': '11:30:00',
            'comentarios': 'Cliente preaprobada con crédito hipotecario bancario.',
        },
        request_only=True,
    ),
    OpenApiExample(
        'Respuesta Perfil Administrador (incluye datos sensibles)',
        summary='Muestra correo privado, teléfono personal, comentarios y usuario creador',
        value={
            'id': 5,
            'propiedad': 1,
            'propiedad_titulo': 'Departamento Vista Panorámica Avenida del Mar',
            'zona_nombre': 'Avenida del Mar, La Serena',
            'cliente_nombre': 'Camila Rojas Fuentes',
            'cliente_email': 'camila.rojas@correo.cl',
            'cliente_telefono': '+56 9 8765 4321',
            'fecha_visita': '2027-03-15',
            'hora_visita': '11:30:00',
            'comentarios': 'Cliente preaprobada con crédito hipotecario bancario.',
            'estado': 'Pendiente',
            'creado_por': 1,
            'creado_por_username': 'admin_demo',
            'creado_por_email': 'admin@inmobiliariacoquimbo.cl',
            'fecha_creacion': '2026-12-10T19:00:00-03:00',
        },
        response_only=True,
        status_codes=['200', '201'],
    ),
    OpenApiExample(
        'Respuesta Perfil Usuario (datos sensibles protegidos)',
        summary='Oculta correo privado, teléfono personal, comentarios internos y correo del creador',
        value={
            'id': 5,
            'propiedad': 1,
            'propiedad_titulo': 'Departamento Vista Panorámica Avenida del Mar',
            'zona_nombre': 'Avenida del Mar, La Serena',
            'cliente_nombre': 'Camila Rojas Fuentes',
            'fecha_visita': '2027-03-15',
            'hora_visita': '11:30:00',
            'estado': 'Pendiente',
            'fecha_creacion': '2026-12-10T19:00:00-03:00',
        },
        response_only=True,
        status_codes=['200', '201'],
    ),
]
