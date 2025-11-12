from rest_framework import permissions
from apps.users.permissions import IsAdminUser


class IsFileOwnerOrAdmin(permissions.BasePermission):
    """
    Разрешение для владельца файла или администратора
    """

    def has_object_permission(self, request, view, obj):
        return request.user and (
                request.user.is_admin or
                obj.user == request.user
        )


class CanAccessUserFiles(permissions.BasePermission):
    """
    Разрешение на доступ к файлам пользователя
    """

    def has_permission(self, request, view):
        # Администраторы имеют доступ ко всем файлам
        if request.user and request.user.is_admin:
            return True

        # Обычные пользователи имеют доступ только к своим файлам
        user_id = request.query_params.get('user_id') or request.data.get('user_id')
        if user_id and str(request.user.id) != str(user_id):
            return False

        return True