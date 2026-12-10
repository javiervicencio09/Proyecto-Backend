from rest_framework.permissions import BasePermission, SAFE_METHODS
from usuarios.decoradores import obtener_rol_usuario


def es_perfil_administrador(user) -> bool:
    """
    Determina si el usuario autenticado corresponde al Perfil Administrador
    (superusuario o miembro del grupo 'Administrador').
    """
    if not user or not user.is_authenticated:
        return False
    return obtener_rol_usuario(user) == 'Administrador'


class EsAdministrador(BasePermission):
    """
    Permite acceso exclusivamente al Perfil Administrador.
    Utilizado en operaciones administrativas críticas como gestión de usuarios.
    """
    message = 'Operación restringida exclusivamente al perfil Administrador.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and es_perfil_administrador(request.user))


class PermisoZona(BasePermission):
    """
    Control de acceso RBAC para Mantenedor N° 1 (Zonas):
    - GET / HEAD / OPTIONS: Cualquier usuario autenticado.
    - POST / PUT / PATCH: Perfil Administrador o Supervisor.
    - DELETE: Exclusivo Perfil Administrador.
    """
    message = 'Tu rol actual no tiene autorización para modificar o eliminar zonas inmobiliarias.'

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        if request.method in SAFE_METHODS:
            return True

        rol = obtener_rol_usuario(user)
        if request.method == 'DELETE':
            self.message = 'La eliminación de zonas es una operación crítica exclusiva del perfil Administrador.'
            return rol == 'Administrador'

        self.message = 'Solo los perfiles Administrador y Supervisor pueden crear o modificar zonas.'
        return rol in ('Administrador', 'Supervisor')


class PermisoPropiedad(BasePermission):
    """
    Control de acceso RBAC para Mantenedor N° 2 (Propiedades):
    - GET / HEAD / OPTIONS: Cualquier usuario autenticado.
    - POST: Administrador, Supervisor o Administrativo (Operador).
    - PUT / PATCH / DELETE: Exclusivo Administrador o Supervisor.
    """
    message = 'Tu rol actual no tiene permisos suficientes sobre el catálogo de propiedades.'

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        if request.method in SAFE_METHODS:
            return True

        rol = obtener_rol_usuario(user)
        if request.method == 'POST':
            self.message = 'Debes contar con un rol operativo asignado para registrar propiedades.'
            return rol in ('Administrador', 'Supervisor', 'Administrativo')

        self.message = 'Solo los perfiles Administrador y Supervisor pueden editar o eliminar propiedades.'
        return rol in ('Administrador', 'Supervisor')


class PermisoReservaVisita(BasePermission):
    """
    Control de acceso RBAC para Transacción del Negocio (Reservas de Visitas):
    - GET / HEAD / OPTIONS: Cualquier usuario autenticado.
    - POST: Administrador, Supervisor o Administrativo (captación comercial).
    - PUT / PATCH: Administrador o Supervisor (gestión y cambio de estado).
    - DELETE: Exclusivo Administrador.
    """
    message = 'Tu rol actual no tiene permisos para ejecutar esta acción sobre las reservas de visitas.'

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        if request.method in SAFE_METHODS:
            return True

        rol = obtener_rol_usuario(user)
        if request.method == 'POST':
            self.message = 'Debes tener un rol asignado (Administrativo, Supervisor o Administrador) para agendar visitas.'
            return rol in ('Administrador', 'Supervisor', 'Administrativo')

        if request.method in ('PUT', 'PATCH'):
            self.message = 'Solo los perfiles Administrador y Supervisor pueden modificar reservas o cambiar su estado.'
            return rol in ('Administrador', 'Supervisor')

        if request.method == 'DELETE':
            self.message = 'La eliminación definitiva de registros transaccionales está reservada al perfil Administrador.'
            return rol == 'Administrador'

        return False
