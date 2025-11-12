import os
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


def get_user_storage_path(user):
    """
    Получение пути к хранилищу пользователя
    """
    return os.path.join(settings.MEDIA_ROOT, f'user_{user.storage_path}')


def ensure_user_storage_exists(user):
    """
    Создание директории для хранения файлов пользователя
    """
    storage_path = get_user_storage_path(user)
    if not os.path.exists(storage_path):
        os.makedirs(storage_path, exist_ok=True)
        logger.info(f"Создана директория хранилища для пользователя {user.username}")


def delete_user_storage(user):
    """
    Удаление хранилища пользователя
    """
    import shutil
    storage_path = get_user_storage_path(user)
    if os.path.exists(storage_path):
        shutil.rmtree(storage_path)
        logger.info(f"Удалено хранилище пользователя {user.username}")


def format_file_size(size_bytes):
    """
    Форматирование размера файла в читаемый вид
    """
    if size_bytes == 0:
        return "0 B"

    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1

    return f"{size_bytes:.2f} {size_names[i]}"