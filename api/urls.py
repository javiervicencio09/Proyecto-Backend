from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework.routers import DefaultRouter

from .views import (
    DocumentedTokenObtainPairView,
    DocumentedTokenRefreshView,
    DocumentedTokenVerifyView,
    PerfilActualAPIView,
    PropiedadViewSet,
    ReservaVisitaViewSet,
    UsuarioViewSet,
    ZonaViewSet,
)

app_name = 'api'

router = DefaultRouter()
router.register(r'zonas', ZonaViewSet, basename='zona')
router.register(r'propiedades', PropiedadViewSet, basename='propiedad')
router.register(r'visitas', ReservaVisitaViewSet, basename='visita')
router.register(r'usuarios', UsuarioViewSet, basename='usuario')

urlpatterns = [
    # Documentación OpenAPI 3.0 y Swagger UI interactivo
    path('schema/', SpectacularAPIView.as_view(), name='schema'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='api:schema'), name='swagger_ui'),
    path('redoc/', SpectacularRedocView.as_view(url_name='api:schema'), name='redoc'),

    # Autenticación JSON Web Token (SimpleJWT)
    path('token/', DocumentedTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', DocumentedTokenRefreshView.as_view(), name='token_refresh'),
    path('token/verify/', DocumentedTokenVerifyView.as_view(), name='token_verify'),

    # Perfil del usuario autenticado
    path('me/', PerfilActualAPIView.as_view(), name='perfil_actual'),

    # Recursos RESTful (Mantenedores y Transacción del Negocio)
    path('', include(router.urls)),
]
