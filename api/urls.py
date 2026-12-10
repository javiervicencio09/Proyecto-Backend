from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

from .views import (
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
    # Autenticación JSON Web Token (SimpleJWT)
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('token/verify/', TokenVerifyView.as_view(), name='token_verify'),

    # Perfil del usuario autenticado
    path('me/', PerfilActualAPIView.as_view(), name='perfil_actual'),

    # Recursos RESTful (Mantenedores y Transacción del Negocio)
    path('', include(router.urls)),
]
