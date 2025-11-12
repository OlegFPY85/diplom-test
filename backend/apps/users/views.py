import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.contrib.auth import login, logout, authenticate
from django.db import transaction
from .models import CustomUser
from .serializers import (
    UserRegistrationSerializer,
    UserLoginSerializer,
    UserSerializer,
    UserUpdateSerializer
)
from .permissions import IsAdminUser, IsOwnerOrAdmin

logger = logging.getLogger(__name__)


class AuthViewSet(viewsets.ViewSet):
    """
    ViewSet для аутентификации и регистрации
    """
    permission_classes = [AllowAny]

    @action(detail=False, methods=['post'])
    def register(self, request):
        """
        Регистрация пользователя (требование задания)
        """
        logger.info(f"Запрос на регистрацию пользователя: {request.data.get('username')}")

        serializer = UserRegistrationSerializer(data=request.data)

        if serializer.is_valid():
            try:
                with transaction.atomic():
                    user = serializer.save()
                    login(request, user)

                logger.info(f"Пользователь {user.username} успешно зарегистрирован")
                return Response(
                    {'user': UserSerializer(user).data},
                    status=status.HTTP_201_CREATED
                )

            except Exception as e:
                logger.error(f"Ошибка при регистрации пользователя: {str(e)}")
                return Response(
                    {'error': 'Внутренняя ошибка сервера'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

        logger.warning(f"Ошибка валидации при регистрации: {serializer.errors}")
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def login(self, request):
        """
        Аутентификация пользователя (требование задания)
        """
        username = request.data.get('username')
        logger.info(f"Попытка входа пользователя: {username}")

        serializer = UserLoginSerializer(data=request.data)
        if serializer.is_valid():
            user = authenticate(
                username=serializer.validated_data['username'],
                password=serializer.validated_data['password']
            )

            if user is not None:
                login(request, user)
                logger.info(f"Пользователь {username} успешно вошел в систему")
                return Response({
                    'user': UserSerializer(user).data,
                })

            logger.warning(f"Неудачная аутентификация для пользователя: {username}")
            return Response(
                {'error': 'Неверные учетные данные'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def logout(self, request):
        """
        Выход пользователя из системы (требование задания)
        """
        if request.user.is_authenticated:
            logger.info(f"Пользователь {request.user.username} вышел из системы")
            logout(request)

        return Response({'message': 'Успешный выход из системы'})


class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet для управления пользователями (требование задания)
    """
    queryset = CustomUser.objects.all()
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ['update', 'partial_update']:
            return UserUpdateSerializer
        return UserSerializer

    def get_permissions(self):
        """
        Настройка разрешений в зависимости от действия
        """
        if self.action in ['list', 'destroy', 'update', 'partial_update']:
            return [IsAuthenticated(), IsAdminUser()]
        elif self.action in ['retrieve', 'me']:
            return [IsAuthenticated(), IsOwnerOrAdmin()]
        return [IsAuthenticated()]

    def get_queryset(self):
        """
        Администраторы видят всех пользователей, обычные пользователи - только себя
        """
        if self.request.user.is_admin:
            return CustomUser.objects.all()
        return CustomUser.objects.filter(id=self.request.user.id)

    def destroy(self, request, *args, **kwargs):
        """
        Удаление пользователя (требование задания)
        """
        instance = self.get_object()
        username = instance.username
        self.perform_destroy(instance)
        logger.info(f"Пользователь {username} удален администратором {request.user.username}")
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['get'])
    def me(self, request):
        """
        Получение информации о текущем пользователе
        """
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)