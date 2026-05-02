from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    email = models.EmailField(unique=True, verbose_name="Email")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Телефон")
    avatar = models.ImageField(
        upload_to="avatars/", blank=True, null=True, verbose_name="Аватар"
    )
    is_manager = models.BooleanField(default=False, verbose_name="Менеджер")
    email_verified = models.BooleanField(
        default=False, verbose_name="Email подтвержден"
    )
    email_verification_token = models.CharField(
        max_length=100, blank=True, verbose_name="Токен верификации"
    )
    token_created_at = models.DateTimeField(
        null=True, blank=True, verbose_name="Время создания токена"
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        permissions = [
            ("can_view_all_mailings", "Может просматривать все рассылки"),
            ("can_disable_mailings", "Может отключать рассылки"),
        ]

    def __str__(self):
        return self.email

    def is_token_valid(self, token):
        """Проверка валидности токена (24 часа)"""
        if not self.email_verification_token or not self.token_created_at:
            return False
        if self.email_verification_token != token:
            return False
        # Токен действителен 24 часа
        if (timezone.now() - self.token_created_at).total_seconds() > 86400:
            return False
        return True

    def generate_verification_token(self):
        """Генерация токена для подтверждения email"""
        import secrets

        token = secrets.token_urlsafe(32)
        self.email_verification_token = token
        self.token_created_at = timezone.now()
        self.save(update_fields=["email_verification_token", "token_created_at"])
        return token

    def block(self):
        self.is_active = False
        self.save()

    def unblock(self):
        self.is_active = True
        self.save()
