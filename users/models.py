from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    name = models.CharField('Имя', max_length=150, default='')
    REQUIRED_FIELDS = ['email', 'name']

    def __str__(self):
        return self.name or self.username

    class Meta:
        db_table = 'auth_user'
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
