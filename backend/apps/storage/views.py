import os
import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from .models import UserFile
from .serializers import (
    UserFileSerializer,
    UserFileUploadSerializer,
    UserFileUpdateSerializer,
    PublicFileSerializer
)
from .permissions import IsFileOwnerOrAdmin, CanAccessUserFiles
from .utils import ensure_user_storage_exists, format_file_size

logger = logging.getLogger(__name__)


class FileViewSet(viewsets.ModelViewSet):
    """
    ViewSet для управления файлами (требование задания)
    """
    serializer_class = UserFileSerializer
    permission_classes = [CanAccessUserFiles, IsFileOwnerOrAdmin]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        """
        Администраторы видят все файлы, обычные пользователи - только свои
        """
        user = self.request.user

        if user.is_admin:
            # Администраторы могут фильтровать по пользователю
            user_id = self.request.query_params.get('user_id')
            if user_id:
                return UserFile.objects.filter(user_id=user_id)
            return UserFile.objects.all()

        return UserFile.objects.filter(user=user)

    def get_serializer_class(self):
        if self.action == 'create':
            return UserFileUploadSerializer
        elif self.action in ['update', 'partial_update']:
            return UserFileUpdateSerializer
        return UserFileSerializer

    def create(self, request):
        """
        Загрузка файла в хранилище (требование задания)
        """
        logger.info(f"Запрос на загрузку файла от пользователя {request.user.username}")

        serializer = UserFileUploadSerializer(data=request.data)
        if serializer.is_valid():
            try:
                file_obj = request.FILES['file']
                ensure_user_storage_exists(request.user)

                user_file = UserFile.objects.create(
                    user=request.user,
                    file=file_obj,
                    original_name=file_obj.name,
                    size=file_obj.size,
                    comment=serializer.validated_data.get('comment', '')
                )

                logger.info(
                    f"Файл {user_file.original_name} "
                    f"({format_file_size(user_file.size)}) "
                    f"успешно загружен пользователем {request.user.username}"
                )

                return Response(
                    UserFileSerializer(user_file).data,
                    status=status.HTTP_201_CREATED
                )

            except Exception as e:
                logger.error(f"Ошибка при загрузке файла: {str(e)}")
                return Response(
                    {'error': 'Ошибка при загрузке файла'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def update(self, request, *args, **kwargs):
        """
        Переименование файла или изменение комментария (требование задания)
        """
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)

        if serializer.is_valid():
            serializer.save()
            logger.info(
                f"Файл {instance.original_name} обновлен пользователем {request.user.username}"
            )
            return Response(UserFileSerializer(instance).data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, *args, **kwargs):
        """
        Удаление файла из хранилища (требование задания)
        """
        instance = self.get_object()
        file_name = instance.original_name
        instance.delete()

        logger.info(
            f"Файл {file_name} удален пользователем {request.user.username}"
        )

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """
        Скачивание файла (требование задания)
        """
        user_file = self.get_object()

        try:
            user_file.increment_download_count()

            response = FileResponse(
                user_file.file.open('rb'),
                filename=user_file.original_name,
                as_attachment=True
            )

            logger.info(
                f"Файл {user_file.original_name} скачан пользователем {request.user.username}"
            )

            return response

        except FileNotFoundError:
            logger.error(f"Файл не найден: {user_file.file.path}")
            raise Http404("Файл не найден")

    @action(detail=True, methods=['post'])
    def make_public(self, request, pk=None):
        """
        Создание публичной ссылки (требование задания)
        """
        user_file = self.get_object()
        user_file.is_public = True
        user_file.save()

        public_url = request.build_absolute_uri(
            f'/api/storage/public/{user_file.public_url}/download/'
        )

        logger.info(
            f"Создана публичная ссылка для файла {user_file.original_name}"
        )

        return Response({
            'public_url': public_url,
            'message': 'Публичная ссылка создана'
        })

    @action(detail=True, methods=['post'])
    def make_private(self, request, pk=None):
        """
        Отключение публичной ссылки
        """
        user_file = self.get_object()
        user_file.is_public = False
        user_file.save()

        logger.info(
            f"Публичная ссылка для файла {user_file.original_name} отключена"
        )

        return Response({'message': 'Публичная ссылка отключена'})


class PublicFileViewSet(viewsets.ViewSet):
    """
    ViewSet для публичного доступа к файлам (требование задания)
    """
    permission_classes = []  # Публичный доступ
    authentication_classes = []  # Без аутентификации

    @action(detail=False, methods=['get'], url_path='(?P<public_url>[^/.]+)/download')
    def download_public(self, request, public_url=None):
        """
        Скачивание файла по публичной ссылке (требование задания)
        """
        try:
            user_file = get_object_or_404(
                UserFile,
                public_url=public_url,
                is_public=True
            )

            user_file.increment_download_count()

            response = FileResponse(
                user_file.file.open('rb'),
                filename=user_file.original_name,
                as_attachment=True
            )

            logger.info(
                f"Файл {user_file.original_name} скачан по публичной ссылке"
            )

            return response

        except FileNotFoundError:
            logger.error(f"Файл не найден для публичной ссылки: {public_url}")
            raise Http404("Файл не найден")

    @action(detail=False, methods=['get'], url_path='(?P<public_url>[^/.]+)/info')
    def get_public_info(self, request, public_url=None):
        """
        Получение информации о файле по публичной ссылке
        """
        user_file = get_object_or_404(
            UserFile,
            public_url=public_url,
            is_public=True
        )

        serializer = PublicFileSerializer(user_file)
        return Response(serializer.data)