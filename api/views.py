from django.contrib.auth.models import User
from django.db.models import Count, Q
from rest_framework import status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from propiedades.models import Propiedad, ReservaVisita
from zonas.models import Zona

from .permissions import (
    EsAdministrador,
    PermisoPropiedad,
    PermisoReservaVisita,
    PermisoZona,
    es_perfil_administrador,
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
            # Recomendación de seguridad IA: evitar inferencia/búsqueda por correo privado
            # cuando la consulta proviene de un perfil no administrador.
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

    def get(self, request):
        if es_perfil_administrador(request.user):
            serializer = UsuarioAdminSerializer(request.user)
        else:
            serializer = PerfilUsuarioPublicoSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)
