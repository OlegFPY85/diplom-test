import os
import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator, validate_email
from django.core.exceptions import ValidationError


def validate_password_strength(value):
    """Валидация пароля по требованиям задания"""
    if len(value) < 6:
        raise ValidationError('Пароль должен содержать минимум 6 символов')
    if not any(c.isupper() for c in value):
        raise ValidationError('Пароль должен содержать хотя бы одну заглавную букву')
    if not any(c.isdigit() for c in value):
        raise ValidationError('Пароль должен содержать хотя бы одну цифру')
    if not any(c in '!@#$%^&*(),.?":{}|<>' for c in value):
        raise ValidationError('Пароль должен содержать хотя бы один специальный символ')


class CustomUser(AbstractUser):
    # Валидатор для логина (требование задания)
    username_validator = RegexValidator(
        regex=r'^[a-zA-Z][a-zA-Z0-9]{3,19}$',
        message='Логин должен содержать только латинские буквы и цифры, начинаться с буквы и быть от 4 до 20 символов'
    )

    username = models.CharField(
        max_length=20,
        unique=True,
        validators=[username_validator],
        error_messages={
            'unique': "Пользователь с таким логином уже существует.",
        },
        verbose_name='Логин'
    )

    email = models.EmailField(
        unique=True,
        validators=[validate_email],
        verbose_name='Email',
        error_messages={
            'unique': "Пользователь с таким email уже существует.",
        }
    )

    full_name = models.CharField(
        max_length=100,
        verbose_name='Полное имя'
    )

    is_admin = models.BooleanField(
        default=False,
        verbose_name='Администратор'
    )

    # Путь к хранилищу пользователя (требование задания)
    storage_path = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        verbose_name='Путь к хранилищу'
    )

    date_joined = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата регистрации'
    )

    # Переопределяем поле password для добавления валидации
    password = models.CharField(
        max_length=128,
        validators=[validate_password_strength],
        verbose_name='Пароль'
    )

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email', 'full_name']

    class Meta:
        db_table = 'users'
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        ordering = ['-date_joined']

    def __str__(self):
        return f"{self.username} ({self.full_name})"

    def save(self, *args, **kwargs):
        # Хеширование пароля при сохранении
        if self.password and not self.password.startswith('pbkdf2_sha256$'):
            self.set_password(self.password)
        super().save(*args, **kwargs)