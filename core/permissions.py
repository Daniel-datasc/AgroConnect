from rest_framework.permissions import BasePermission

from .roles import agricultor_de, es_admin


class EsAdministrador(BasePermission):
    message = "Solo un administrador puede realizar esta acción."

    def has_permission(self, request, view):
        return es_admin(request.user)


class AdministradorOPropietario(BasePermission):
    """El administrador accede a todo; el agricultor solo a lo que le pertenece."""

    message = "No tienes permisos sobre este recurso."

    def has_permission(self, request, view):
        usuario = request.user
        if not usuario.is_authenticated:
            return False
        return es_admin(usuario) or agricultor_de(usuario) is not None

    def has_object_permission(self, request, view, obj):
        return es_admin(request.user) or obj.propietario_id == request.user.id
