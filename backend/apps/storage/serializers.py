from rest_framework import serializers
from .models import UserFile


class UserFileSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user.username', read_only=True)
    user_full_name = serializers.CharField(source='user.full_name', read_only=True)

    class Meta:
        model = UserFile
        fields = (
            'id', 'original_name', 'comment', 'size',
            'upload_date', 'last_download', 'download_count',
            'public_url', 'is_public', 'user_username', 'user_full_name'
        )
        read_only_fields = (
            'id', 'size', 'upload_date', 'last_download',
            'download_count', 'public_url', 'user_username', 'user_full_name'
        )


class UserFileUploadSerializer(serializers.Serializer):
    """
    Сериализатор для загрузки файлов
    """
    file = serializers.FileField()
    comment = serializers.CharField(required=False, allow_blank=True)


class UserFileUpdateSerializer(serializers.ModelSerializer):
    """
    Сериализатор для обновления файлов
    """

    class Meta:
        model = UserFile
        fields = ('original_name', 'comment')


class PublicFileSerializer(serializers.ModelSerializer):
    """
    Сериализатор для публичного доступа к файлам
    """

    class Meta:
        model = UserFile
        fields = ('original_name', 'size', 'upload_date')