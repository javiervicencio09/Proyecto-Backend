from django.contrib.auth.models import User
from django.db.models import Count, Q
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

from propiedades.models import Propiedad, ReservaVisita
from zonas.models import Zona

from .permissions import (
    EsAdministrador,
    PermisoPropiedad,
    PermisoReservaVisita,
    PermisoZona,
    es_perfil_administrador,
)
from .schemas import (
    EJEMPLOS_LOGIN_JWT,
    EJEMPLOS_PROPIEDAD,
    EJEMPLOS_VISITA,
    EJEMPLOS_ZONA,
    PARAMETROS_FILTRO_PROPIEDADES,
    PARAMETROS_FILTRO_USUARIOS,
    PARAMETROS_FILTRO_VISITAS,
    PARAMETROS_FILTRO_ZONAS,
    RespuestaEliminacionJSONSerializer,
    RespuestaErrorJSONSerializer,
)
from .serializers import (
    PerfilUsuarioPublicoSerializer,
    PropiedadAdminSerializer,
    PropiedadPublicSerializer,
    ReservaVisitaAdminSerializer,
    ReservaVisitaUsuarioSerializer,
    UsuarioAdminSerializer,
    ZonaSerializer,
)


# ==============================================================================
# VISTAS JWT DOCUMENTADAS PARA SWAGGER / OPENAPI
# ==============================================================================


@extend_schema_view(
    post=extend_schema(
        tags=['Autenticación JWT'],
        summary='Obtener par de tokens JWT (Access y Refresh)',
        description=(
            'Valida las credenciales del usuario y retorna un `access` token (vigencia 30 min) '
            'y un `refresh` token (vigencia 24 h). Copia el valor `access` y úsalo en el botón **Authorize**.'
        ),
        examples=EJEMPLOS_LOGIN_JWT,
        responses={
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
        },
    )
)
class DocumentedTokenObtainPairView(TokenObtainPairView):
    pass


@extend_schema_view(
    post=extend_schema(
        tags=['Autenticación JWT'],
        summary='Renovar Access Token mediante Refresh Token',
        description=(
            'Recibe un `refresh` token vigente y emite un nuevo `access` token junto con un '
            'nuevo `refresh` token rotado (invalidando el anterior en lista negra).'
        ),
        responses={
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
        },
    )
)
class DocumentedTokenRefreshView(TokenRefreshView):
    pass


@extend_schema_view(
    post=extend_schema(
        tags=['Autenticación JWT'],
        summary='Verificar firma y vigencia de un token JWT',
        description='Valida si un token (`access` o `refresh`) es auténtico y no ha expirado.',
        responses={
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
        },
    )
)
class DocumentedTokenVerifyView(TokenVerifyView):
    pass


# ==============================================================================
# MIXIN COMÚN PARA ELIMINACIÓN CON RESPUESTA JSON DESCRIPTIVA
# ==============================================================================


class EliminacionConRespuestaJSONMixin:
    """
    Sobrescribe destroy() para devolver siempre una respuesta JSON estructurada
    y descriptiva al eliminar un recurso (código HTTP 200 OK).
    """
    nombre_recurso = 'Registro'

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        recurso_id = instance.pk
        representacion = str(instance)
        self.perform_destroy(instance)
        return Response(
            {
                'error': False,
                'codigo_http': status.HTTP_200_OK,
                'mensaje': f"{self.nombre_recurso} '{representacion}' eliminado correctamente.",
                'id_eliminado': recurso_id,
            },
            status=status.HTTP_200_OK,
        )


# ==============================================================================
# MANTENEDOR N° 1: ZONAS INMOBILIARIAS
# ==============================================================================


@extend_schema_view(
    list=extend_schema(
        tags=['Mantenedor 1 - Zonas'],
        summary='Listar zonas inmobiliarias',
        description='Retorna el listado paginado de zonas con conteo de propiedades y filtros opcionales.',
        parameters=PARAMETROS_FILTRO_ZONAS,
        responses={200: ZonaSerializer, 401: RespuestaErrorJSONSerializer},
    ),
    retrieve=extend_schema(
        tags=['Mantenedor 1 - Zonas'],
        summary='Consultar detalle de una zona',
        examples=EJEMPLOS_ZONA,
        responses={200: ZonaSerializer, 401: RespuestaErrorJSONSerializer, 404: RespuestaErrorJSONSerializer},
    ),
    create=extend_schema(
        tags=['Mantenedor 1 - Zonas'],
        summary='Registrar nueva zona (Administrador / Supervisor)',
        examples=EJEMPLOS_ZONA,
        responses={
            201: ZonaSerializer,
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
        },
    ),
    update=extend_schema(
        tags=['Mantenedor 1 - Zonas'],
        summary='Actualizar completamente una zona (Administrador / Supervisor)',
        examples=EJEMPLOS_ZONA,
        responses={
            200: ZonaSerializer,
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
            404: RespuestaErrorJSONSerializer,
        },
    ),
    partial_update=extend_schema(
        tags=['Mantenedor 1 - Zonas'],
        summary='Modificar parcialmente una zona (Administrador / Supervisor)',
        responses={
            200: ZonaSerializer,
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
            404: RespuestaErrorJSONSerializer,
        },
    ),
    destroy=extend_schema(
        tags=['Mantenedor 1 - Zonas'],
        summary='Eliminar una zona (Exclusivo Administrador)',
        responses={
            200: RespuestaEliminacionJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
            404: RespuestaErrorJSONSerializer,
        },
    ),
)
class ZonaViewSet(EliminacionConRespuestaJSONMixin, viewsets.ModelViewSet):
    """
    API RESTful para el Mantenedor N° 1: Zonas Inmobiliarias.
    Soporta operaciones GET, POST, PUT, PATCH y DELETE según rol.
    """
    serializer_class = ZonaSerializer
    permission_classes = [IsAuthenticated, PermisoZona]
    nombre_recurso = 'Zona'

    def get_queryset(self):
        queryset = Zona.objects.annotate(total_propiedades=Count('propiedades')).order_by('id')
        query = self.request.query_params.get('q', '').strip()
        demanda = self.request.query_params.get('demanda', '').strip()

        if query:
            queryset = queryset.filter(
                Q(nombre__icontains=query) | Q(destacado__icontains=query)
            )
        if demanda:
            queryset = queryset.filter(nivel_demanda__iexact=demanda)

        return queryset


# ==============================================================================
# MANTENEDOR N° 2: PROPIEDADES
# ==============================================================================


@extend_schema_view(
    list=extend_schema(
        tags=['Mantenedor 2 - Propiedades'],
        summary='Listar propiedades (campos adaptados según rol)',
        description=(
            'Lista el catálogo de propiedades. El **Perfil Administrador** recibe también el dato financiero '
            '`comision_agencia`, mientras que el **Perfil Usuario** visualiza únicamente datos públicos/operacionales.'
        ),
        parameters=PARAMETROS_FILTRO_PROPIEDADES,
        examples=EJEMPLOS_PROPIEDAD,
        responses={200: PropiedadAdminSerializer, 401: RespuestaErrorJSONSerializer},
    ),
    retrieve=extend_schema(
        tags=['Mantenedor 2 - Propiedades'],
        summary='Consultar detalle de una propiedad',
        examples=EJEMPLOS_PROPIEDAD,
        responses={200: PropiedadAdminSerializer, 401: RespuestaErrorJSONSerializer, 404: RespuestaErrorJSONSerializer},
    ),
    create=extend_schema(
        tags=['Mantenedor 2 - Propiedades'],
        summary='Registrar nueva propiedad (Roles operativos autenticados)',
        examples=EJEMPLOS_PROPIEDAD,
        responses={
            201: PropiedadAdminSerializer,
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
        },
    ),
    update=extend_schema(
        tags=['Mantenedor 2 - Propiedades'],
        summary='Actualizar propiedad (Administrador / Supervisor)',
        examples=EJEMPLOS_PROPIEDAD,
        responses={
            200: PropiedadAdminSerializer,
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
            404: RespuestaErrorJSONSerializer,
        },
    ),
    partial_update=extend_schema(
        tags=['Mantenedor 2 - Propiedades'],
        summary='Modificar parcialmente propiedad (Administrador / Supervisor)',
        responses={
            200: PropiedadAdminSerializer,
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
            404: RespuestaErrorJSONSerializer,
        },
    ),
    destroy=extend_schema(
        tags=['Mantenedor 2 - Propiedades'],
        summary='Eliminar propiedad (Administrador / Supervisor)',
        responses={
            200: RespuestaEliminacionJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
            404: RespuestaErrorJSONSerializer,
        },
    ),
)
class PropiedadViewSet(EliminacionConRespuestaJSONMixin, viewsets.ModelViewSet):
    """
    API RESTful para el Mantenedor N° 2: Propiedades.
    Selecciona dinámicamente el serializer según el perfil del usuario para
    proteger datos financieros sensibles (comision_agencia).
    """
    permission_classes = [IsAuthenticated, PermisoPropiedad]
    nombre_recurso = 'Propiedad'

    def get_serializer_class(self):
        if es_perfil_administrador(self.request.user):
            return PropiedadAdminSerializer
        return PropiedadPublicSerializer

    def get_queryset(self):
        queryset = Propiedad.objects.select_related('zona').order_by('-id')
        query = self.request.query_params.get('q', '').strip()
        tipo = self.request.query_params.get('tipo', '').strip()
        zona_id = self.request.query_params.get('zona', '').strip()

        if query:
            queryset = queryset.filter(
                Q(titulo__icontains=query) | Q(descripcion__icontains=query)
            )
        if tipo:
            queryset = queryset.filter(tipo__iexact=tipo)
        if zona_id and zona_id.isdigit():
            queryset = queryset.filter(zona_id=int(zona_id))

        return queryset


# ==============================================================================
# TRANSACCIÓN DEL NEGOCIO: RESERVAS DE VISITAS
# ==============================================================================


@extend_schema_view(
    list=extend_schema(
        tags=['Transacción - Reservas de Visitas'],
        summary='Listar reservas de visitas (protección de datos sensibles)',
        description=(
            'Consulta las transacciones de agenda comercial. El **Perfil Administrador** accede a todos los campos '
            '(`cliente_email`, `cliente_telefono`, `comentarios`, `creado_por`), mientras que el **Perfil Usuario** '
            'recibe exclusivamente campos operacionales sin exponer información personal privada.'
        ),
        parameters=PARAMETROS_FILTRO_VISITAS,
        examples=EJEMPLOS_VISITA,
        responses={200: ReservaVisitaAdminSerializer, 401: RespuestaErrorJSONSerializer},
    ),
    retrieve=extend_schema(
        tags=['Transacción - Reservas de Visitas'],
        summary='Consultar detalle de una reserva de visita',
        examples=EJEMPLOS_VISITA,
        responses={
            200: ReservaVisitaAdminSerializer,
            401: RespuestaErrorJSONSerializer,
            404: RespuestaErrorJSONSerializer,
        },
    ),
    create=extend_schema(
        tags=['Transacción - Reservas de Visitas'],
        summary='Registrar nueva reserva de visita',
        description=(
            'Registra una visita vinculando Propiedad, Zona y Usuario autenticado. '
            'Valida que la fecha no sea pasada y que no exista solapamiento horario con otra visita confirmada.'
        ),
        request=ReservaVisitaUsuarioSerializer,
        examples=EJEMPLOS_VISITA,
        responses={
            201: ReservaVisitaAdminSerializer,
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
        },
    ),
    update=extend_schema(
        tags=['Transacción - Reservas de Visitas'],
        summary='Actualizar reserva de visita (Administrador / Supervisor)',
        examples=EJEMPLOS_VISITA,
        responses={
            200: ReservaVisitaAdminSerializer,
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
            404: RespuestaErrorJSONSerializer,
        },
    ),
    partial_update=extend_schema(
        tags=['Transacción - Reservas de Visitas'],
        summary='Modificar estado o datos de una visita (Administrador / Supervisor)',
        responses={
            200: ReservaVisitaAdminSerializer,
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
            404: RespuestaErrorJSONSerializer,
        },
    ),
    destroy=extend_schema(
        tags=['Transacción - Reservas de Visitas'],
        summary='Eliminar registro de visita (Exclusivo Administrador)',
        responses={
            200: RespuestaEliminacionJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
            404: RespuestaErrorJSONSerializer,
        },
    ),
)
class ReservaVisitaViewSet(EliminacionConRespuestaJSONMixin, viewsets.ModelViewSet):
    """
    API RESTful para la Transacción del Negocio: Reservas de Visitas.
    Relaciona Propiedades, Zonas y Usuarios, ocultando correos privados,
    teléfonos personales y comentarios internos a perfiles no administradores.
    """
    permission_classes = [IsAuthenticated, PermisoReservaVisita]
    nombre_recurso = 'Reserva de visita'

    def get_serializer_class(self):
        if es_perfil_administrador(self.request.user):
            return ReservaVisitaAdminSerializer
        return ReservaVisitaUsuarioSerializer

    def get_queryset(self):
        queryset = ReservaVisita.objects.select_related(
            'propiedad',
            'propiedad__zona',
            'creado_por',
        ).order_by('-fecha_visita', '-hora_visita', '-id')

        query = self.request.query_params.get('q', '').strip()
        estado = self.request.query_params.get('estado', '').strip()
        propiedad_id = self.request.query_params.get('propiedad', '').strip()

        if query:
            filtro_texto = Q(cliente_nombre__icontains=query) | Q(propiedad__titulo__icontains=query)
            if es_perfil_administrador(self.request.user):
                filtro_texto |= Q(cliente_email__icontains=query)
            queryset = queryset.filter(filtro_texto)

        if estado:
            queryset = queryset.filter(estado__iexact=estado)
        if propiedad_id and propiedad_id.isdigit():
            queryset = queryset.filter(propiedad_id=int(propiedad_id))

        return queryset

    def perform_create(self, serializer):
        serializer.save(creado_por=self.request.user)


# ==============================================================================
# ADMINISTRACIÓN DE USUARIOS Y PERFIL ACTUAL
# ==============================================================================


@extend_schema_view(
    list=extend_schema(
        tags=['Administración - Usuarios y Perfil'],
        summary='Listar cuentas de usuario (Exclusivo Administrador)',
        parameters=PARAMETROS_FILTRO_USUARIOS,
        responses={
            200: UsuarioAdminSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
        },
    ),
    retrieve=extend_schema(
        tags=['Administración - Usuarios y Perfil'],
        summary='Consultar detalle de usuario (Exclusivo Administrador)',
        responses={
            200: UsuarioAdminSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
            404: RespuestaErrorJSONSerializer,
        },
    ),
    create=extend_schema(
        tags=['Administración - Usuarios y Perfil'],
        summary='Crear usuario con asignación de rol (Exclusivo Administrador)',
        responses={
            201: UsuarioAdminSerializer,
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
        },
    ),
    update=extend_schema(
        tags=['Administración - Usuarios y Perfil'],
        summary='Actualizar usuario y rol (Exclusivo Administrador)',
        responses={
            200: UsuarioAdminSerializer,
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
            404: RespuestaErrorJSONSerializer,
        },
    ),
    partial_update=extend_schema(
        tags=['Administración - Usuarios y Perfil'],
        summary='Modificar parcialmente usuario (Exclusivo Administrador)',
        responses={
            200: UsuarioAdminSerializer,
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
            404: RespuestaErrorJSONSerializer,
        },
    ),
    destroy=extend_schema(
        tags=['Administración - Usuarios y Perfil'],
        summary='Eliminar usuario (Exclusivo Administrador)',
        responses={
            200: RespuestaEliminacionJSONSerializer,
            400: RespuestaErrorJSONSerializer,
            401: RespuestaErrorJSONSerializer,
            403: RespuestaErrorJSONSerializer,
            404: RespuestaErrorJSONSerializer,
        },
    ),
)
class UsuarioViewSet(EliminacionConRespuestaJSONMixin, viewsets.ModelViewSet):
    """
    API RESTful para administración de cuentas de usuario y asignación de roles.
    Acceso restringido exclusivamente al Perfil Administrador.
    """
    serializer_class = UsuarioAdminSerializer
    permission_classes = [IsAuthenticated, EsAdministrador]
    nombre_recurso = 'Usuario'

    def get_queryset(self):
        queryset = User.objects.prefetch_related('groups').order_by('id')
        query = self.request.query_params.get('q', '').strip()
        if query:
            queryset = queryset.filter(
                Q(username__icontains=query)
                | Q(email__icontains=query)
                | Q(first_name__icontains=query)
                | Q(last_name__icontains=query)
            )
        return queryset

    def perform_destroy(self, instance):
        if instance.pk == self.request.user.pk:
            raise ValidationError({'detail': 'No puedes eliminar tu propia cuenta activa de administrador.'})
        super().perform_destroy(instance)


class PerfilActualAPIView(APIView):
    """
    Retorna la información del usuario autenticado mediante el token JWT actual.
    Adapta los campos expuestos según si es Perfil Administrador o Perfil Usuario.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['Administración - Usuarios y Perfil'],
        summary='Consultar perfil del usuario autenticado actualmente',
        description=(
            'Devuelve los datos asociados al token JWT activo. Si el usuario posee rol **Administrador**, '
            'retorna el detalle completo (sin contraseña); si es **Perfil Usuario**, retorna solo campos públicos.'
        ),
        responses={
            200: PerfilUsuarioPublicoSerializer,
            401: RespuestaErrorJSONSerializer,
        },
    )
    def get(self, request):
        if es_perfil_administrador(request.user):
            serializer = UsuarioAdminSerializer(request.user)
        else:
            serializer = PerfilUsuarioPublicoSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)
