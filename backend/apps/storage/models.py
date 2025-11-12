import os
import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone


def user_file_upload_path(instance, filename):
    """
    Генерация пути для файла (требование задания - уникальные имена)
    """
    ext = filename.split('.')[-1]
    unique_filename = f"{uuid.uuid4()}.{ext}"
    return f'user_{instance.user.storage_path}/{unique_filename}'


class UserFile(models.Model):
    """
    Модель файла пользователя (требование задания)
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='files',
        verbose_name='Пользователь'
    )

    file = models.FileField(
        upload_to=user_file_upload_path,
        verbose_name='Файл'
    )

    original_name = models.CharField(
        max_length=255,
        verbose_name='Оригинальное имя файла'
    )

    comment = models.TextField(
        blank=True,
        verbose_name='Комментарий'
    )

    size = models.BigIntegerField(
        default=0,
        verbose_name='Размер файла (байты)'
    )

    upload_date = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата загрузки'
    )

    last_download = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Дата последнего скачивания'
    )

    download_count = models.IntegerField(
        default=0,
        verbose_name='Количество скачиваний'
    )

    # Специальная ссылка (требование задания - обезличенная)
    public_url = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        verbose_name='Публичная ссылка'
    )

    is_public = models.BooleanField(
        default=False,
        verbose_name='Публичный доступ'
    )

    class Meta:
        db_table = 'user_files'
        verbose_name = 'Файл пользователя'
        verbose_name_plural = 'Файлы пользователей'
        ordering = ['-upload_date']
        indexes = [
            models.Index(fields=['user', 'upload_date']),
            models.Index(fields=['public_url']),
        ]

    def __str__(self):
        return f"{self.original_name} ({self.user.username})"

    def save(self, *args, **kwargs):
        # Установка оригинального имени и размера при создании
        if not self.original_name and self.file:
            self.original_name = os.path.basename(self.file.name)

        if self.file and self.size == 0:
            self.size = self.file.size

        super().save(*args, **kwargs)

    def get_file_path(self):
        """Получение относительного пути к файлу"""
        return str(self.file)

    def increment_download_count(self):
        """Увеличение счетчика скачиваний"""
        self.download_count += 1
        self.last_download = timezone.now()
        self.save(update_fields=['download_count', 'last_download'])