from django.core.mail import send_mail
from django.conf import settings
from .models import MailingAttempt


def send_mailing(mailing):
    """Отправляет рассылку всем получателям с batch созданием попыток"""
    if not mailing.can_send():
        return {"success": False, "error": "Рассылка не может быть отправлена"}

    recipients = mailing.recipients.all()
    success_count = 0
    failed_count = 0

    # Список для batch создания
    attempts_to_create = []

    for recipient in recipients:
        try:
            result = send_mail(
                subject=mailing.message.subject,
                message=mailing.message.body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient.email],
                fail_silently=False,
            )

            if result:
                status = "success"
                server_response = "Письмо успешно отправлено"
                success_count += 1
            else:
                status = "failed"
                server_response = "Ошибка отправки"
                failed_count += 1
        except Exception as e:
            status = "failed"
            server_response = str(e)
            failed_count += 1

        # Добавляем в список для batch создания
        attempts_to_create.append(
            MailingAttempt(
                mailing=mailing,
                recipient=recipient,
                status=status,
                server_response=server_response,
            )
        )

    # BATCH CREATE - создаем все записи одной операцией
    if attempts_to_create:
        MailingAttempt.objects.bulk_create(attempts_to_create)

    mailing.update_status()

    return {
        "success": True,
        "total": recipients.count(),
        "success_count": success_count,
        "failed_count": failed_count,
    }


def get_mailing_stats(mailing):
    """Возвращает статистику по рассылке"""
    attempts = mailing.attempts.all()
    return {
        "total_attempts": attempts.count(),
        "success_attempts": attempts.filter(status="success").count(),
        "failed_attempts": attempts.filter(status="failed").count(),
    }
