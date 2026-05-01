from django.conf import settings
from django.core.mail import send_mail


def send_verification_email(user):
    """Отправка письма для подтверждения email"""

    # Генерируем токен
    import secrets

    token = secrets.token_urlsafe(32)
    user.email_verification_token = token
    user.save(update_fields=["email_verification_token"])

    verification_url = f"http://127.0.0.1:8000/users/verify-email/{user.id}/{token}/"

    # Выводим ссылку в консоль
    print("\n" + "=" * 50)
    print("ССЫЛКА ДЛЯ ПОДТВЕРЖДЕНИЯ EMAIL")
    print("=" * 50)
    print(verification_url)
    print("=" * 50 + "\n")

    # Отправляем письмо
    send_mail(
        subject="Подтверждение email",
        message=f"Для подтверждения email перейдите по ссылке: {verification_url}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )
