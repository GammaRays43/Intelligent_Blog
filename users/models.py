from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "管理员"
        AUTHOR = "author", "作者"
        READER = "reader", "读者"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.READER,
        verbose_name="角色",
    )
    bio = models.TextField(blank=True, verbose_name="个人简介")
    avatar = models.URLField(blank=True, verbose_name="头像地址")

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    def __str__(self):
        return self.username

# Create your models here.
