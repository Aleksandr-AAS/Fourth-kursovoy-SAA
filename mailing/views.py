from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.core.cache import cache
from .models import Recipient, Message, Mailing
from .forms import RecipientForm, MessageForm, MailingForm
from .services import send_mailing, get_mailing_stats


def invalidate_user_cache(user):
    """Очищает кеш пользователя"""
    cache.delete(f"user_stats_{user.id}_{user.is_superuser}")
    cache.delete(f"recipient_list_{user.id}_{user.is_superuser}")
    cache.delete(f"mailing_list_{user.id}_{user.is_superuser}")


# ========== Главная страница ==========


@login_required
def home(request):
    """Главная страница со статистикой пользователя"""
    cache_key = f"user_stats_{request.user.id}_{request.user.is_superuser}"
    cache_timeout = getattr(settings, "CACHE_TIMEOUTS", {}).get("home_page", 300)

    context = cache.get(cache_key)

    if context is None:
        if request.user.is_superuser or request.user.is_manager:
            total_mailings = Mailing.objects.count()
            active_mailings = Mailing.objects.filter(is_active=True).count()
            unique_recipients = Recipient.objects.count()
        else:
            total_mailings = Mailing.objects.filter(owner=request.user).count()
            active_mailings = Mailing.objects.filter(
                owner=request.user, is_active=True
            ).count()
            unique_recipients = Recipient.objects.filter(owner=request.user).count()

        context = {
            "total_mailings": total_mailings,
            "active_mailings": active_mailings,
            "unique_recipients": unique_recipients,
        }
        cache.set(cache_key, context, cache_timeout)

    return render(request, "mailing/home.html", context)


# ========== Получатели (CRUD) ==========


@login_required
def recipient_list(request):
    """Список получателей"""
    cache_key = f"recipient_list_{request.user.id}_{request.user.is_superuser}"
    cache_timeout = getattr(settings, "CACHE_TIMEOUTS", {}).get("recipient_list", 120)

    recipients = cache.get(cache_key)

    if recipients is None:
        if request.user.is_superuser or request.user.is_manager:
            recipients = Recipient.objects.all()
        else:
            recipients = Recipient.objects.filter(owner=request.user)
        cache.set(cache_key, recipients, cache_timeout)

    return render(request, "mailing/recipient_list.html", {"recipients": recipients})


@login_required
def recipient_create(request):
    """Создание получателя"""
    if request.method == "POST":
        form = RecipientForm(request.POST)
        if form.is_valid():
            recipient = form.save(commit=False)
            recipient.owner = request.user
            recipient.save()
            invalidate_user_cache(request.user)
            messages.success(request, "Получатель успешно добавлен!")
            return redirect("mailing:recipient_list")
    else:
        form = RecipientForm()
    return render(
        request,
        "mailing/recipient_form.html",
        {"form": form, "title": "Добавление получателя"},
    )


@login_required
def recipient_update(request, pk):
    """Редактирование получателя"""
    recipient = get_object_or_404(Recipient, pk=pk)

    if (
        recipient.owner != request.user
        and not request.user.is_superuser
        and not request.user.is_manager
    ):
        messages.error(request, "У вас нет прав для редактирования этого получателя")
        return redirect("mailing:recipient_list")

    if request.method == "POST":
        form = RecipientForm(request.POST, instance=recipient)
        if form.is_valid():
            form.save()
            invalidate_user_cache(request.user)
            messages.success(request, "Получатель успешно обновлен!")
            return redirect("mailing:recipient_list")
    else:
        form = RecipientForm(instance=recipient)
    return render(
        request,
        "mailing/recipient_form.html",
        {"form": form, "title": "Редактирование получателя"},
    )


@login_required
def recipient_delete(request, pk):
    """Удаление получателя"""
    recipient = get_object_or_404(Recipient, pk=pk)

    if (
        recipient.owner != request.user
        and not request.user.is_superuser
        and not request.user.is_manager
    ):
        messages.error(request, "У вас нет прав для удаления этого получателя")
        return redirect("mailing:recipient_list")

    recipient.delete()
    invalidate_user_cache(request.user)
    messages.success(request, "Получатель успешно удален!")
    return redirect("mailing:recipient_list")


# ========== Сообщения (CRUD) ==========


@login_required
def message_list(request):
    """Список сообщений"""
    messages_list = Message.objects.all()
    return render(request, "mailing/message_list.html", {"messages": messages_list})


@login_required
def message_create(request):
    """Создание сообщения"""
    if request.method == "POST":
        form = MessageForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Сообщение успешно создано!")
            return redirect("mailing:message_list")
    else:
        form = MessageForm()
    return render(
        request,
        "mailing/message_form.html",
        {"form": form, "title": "Создание сообщения"},
    )


@login_required
def message_update(request, pk):
    """Редактирование сообщения"""
    message = get_object_or_404(Message, pk=pk)
    if request.method == "POST":
        form = MessageForm(request.POST, instance=message)
        if form.is_valid():
            form.save()
            messages.success(request, "Сообщение успешно обновлено!")
            return redirect("mailing:message_list")
    else:
        form = MessageForm(instance=message)
    return render(
        request,
        "mailing/message_form.html",
        {"form": form, "title": "Редактирование сообщения"},
    )


@login_required
def message_delete(request, pk):
    """Удаление сообщения"""
    message = get_object_or_404(Message, pk=pk)
    message.delete()
    messages.success(request, "Сообщение успешно удалено!")
    return redirect("mailing:message_list")


# ========== Рассылки (CRUD) ==========


@login_required
def mailing_list(request):
    """Список рассылок"""
    cache_key = f"mailing_list_{request.user.id}_{request.user.is_superuser}"
    cache_timeout = getattr(settings, "CACHE_TIMEOUTS", {}).get("mailing_list", 120)

    mailings = cache.get(cache_key)

    if mailings is None:
        if request.user.is_superuser or request.user.is_manager:
            mailings = Mailing.objects.all()
        else:
            mailings = Mailing.objects.filter(owner=request.user)
        cache.set(cache_key, mailings, cache_timeout)

    return render(request, "mailing/mailing_list.html", {"mailings": mailings})


@login_required
def mailing_detail(request, pk):
    """Детальная страница рассылки"""
    mailing = get_object_or_404(Mailing, pk=pk)
    mailing.update_status()
    stats = get_mailing_stats(mailing)
    return render(
        request, "mailing/mailing_detail.html", {"mailing": mailing, "stats": stats}
    )


@login_required
def mailing_create(request):
    """Создание рассылки"""
    if request.method == "POST":
        form = MailingForm(request.POST)
        if form.is_valid():
            mailing = form.save(commit=False)
            mailing.owner = request.user
            mailing.save()
            form.save_m2m()
            mailing.update_status()
            invalidate_user_cache(request.user)
            messages.success(request, "Рассылка успешно создана!")
            return redirect("mailing:mailing_list")
    else:
        form = MailingForm()
    return render(
        request,
        "mailing/mailing_form.html",
        {"form": form, "title": "Создание рассылки"},
    )


@login_required
def mailing_update(request, pk):
    """Редактирование рассылки"""
    mailing = get_object_or_404(Mailing, pk=pk)

    if (
        mailing.owner != request.user
        and not request.user.is_superuser
        and not request.user.is_manager
    ):
        messages.error(request, "У вас нет прав для редактирования этой рассылки")
        return redirect("mailing:mailing_list")

    if request.method == "POST":
        form = MailingForm(request.POST, instance=mailing)
        if form.is_valid():
            form.save()
            mailing.update_status()
            invalidate_user_cache(request.user)
            messages.success(request, "Рассылка успешно обновлена!")
            return redirect("mailing:mailing_list")
    else:
        form = MailingForm(instance=mailing)
    return render(
        request,
        "mailing/mailing_form.html",
        {"form": form, "title": "Редактирование рассылки"},
    )


@login_required
def mailing_delete(request, pk):
    """Удаление рассылки"""
    mailing = get_object_or_404(Mailing, pk=pk)

    if (
        mailing.owner != request.user
        and not request.user.is_superuser
        and not request.user.is_manager
    ):
        messages.error(request, "У вас нет прав для удаления этой рассылки")
        return redirect("mailing:mailing_list")

    mailing.delete()
    invalidate_user_cache(request.user)
    messages.success(request, "Рассылка успешно удалена!")
    return redirect("mailing:mailing_list")


@login_required
def mailing_send(request, pk):
    """Отправка рассылки"""
    mailing = get_object_or_404(Mailing, pk=pk)

    if (
        mailing.owner != request.user
        and not request.user.is_superuser
        and not request.user.is_manager
    ):
        messages.error(request, "У вас нет прав для отправки этой рассылки")
        return redirect("mailing:mailing_list")

    if mailing.can_send():
        result = send_mailing(mailing)
        if result["success"]:
            invalidate_user_cache(request.user)
            messages.success(
                request,
                f'Рассылка отправлена! Успешно: {result["success_count"]}, Ошибок: {result["failed_count"]}',
            )
        else:
            messages.error(request, result["error"])
    else:
        messages.error(
            request, "Рассылка не может быть отправлена (неактивна или завершена)"
        )
    return redirect("mailing:mailing_detail", pk=pk)
