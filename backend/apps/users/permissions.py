from rest_framework import permissions

class IsAdminUser(permissions.BasePermission):
    """
    Разрешение только для администраторов
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_admin

class IsOwnerOrAdmin(permissions.BasePermission):
    """
    Разрешение для владельца или администратора
    """
    def has_object_permission(self, request, view, obj):
        return request.user and (
            request.user.is_admin or
            (hasattr(obj, 'user') and obj.user == request.user) or
            (hasattr(obj, 'id') and obj.id == request.user.id)
        )