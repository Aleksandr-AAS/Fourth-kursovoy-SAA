from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import (
    PasswordResetView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetCompleteView,
)
from django.urls import reverse_lazy
from .models import User
from .forms import (
    RegisterForm,
    LoginForm,
    ProfileForm,
    CustomPasswordResetForm,
    CustomSetPasswordForm,
)


def register_view(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False  # Неактивен до подтверждения
            user.email_verified = False
            user.save()

            # Генерируем токен вручную
            import secrets

            token = secrets.token_urlsafe(32)
            user.email_verification_token = token
            user.save(update_fields=["email_verification_token"])

            # Формируем ссылку для подтверждения
            verification_url = (
                f"http://127.0.0.1:8000/users/verify-email/{user.id}/{token}/"
            )

            # ВЫВОДИМ ССЫЛКУ В КОНСОЛЬ
            print("\n" + "=" * 60)
            print("🔐 ПОДТВЕРЖДЕНИЕ EMAIL")
            print("=" * 60)
            print(f"Пользователь: {user.email}")
            print(f"Ссылка для подтверждения: {verification_url}")
            print("=" * 60 + "\n")

            messages.success(
                request,
                "Регистрация прошла успешно! Для входа подтвердите email по ссылке из консоли.",
            )
            return redirect("users:login")
    else:
        form = RegisterForm()
    return render(request, "users/register.html", {"form": form})


def verify_email_view(request, user_id, token):
    """Подтверждение email по токену"""
    user = get_object_or_404(User, pk=user_id)

    if user.email_verified:
        messages.info(request, "Email уже был подтвержден")
        return redirect("users:login")

    if user.email_verification_token == token:
        user.email_verified = True
        user.is_active = True
        user.email_verification_token = ""
        user.save()
        print(f"\n✅ Email подтвержден: {user.email}\n")
        messages.success(request, "Email успешно подтвержден! Теперь вы можете войти.")
    else:
        messages.error(request, "Неверная ссылка подтверждения.")

    return redirect("users:login")


def login_view(request):
    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if not user.email_verified:
                messages.error(
                    request,
                    "Пожалуйста, подтвердите email перед входом. Ссылка для подтверждения была отправлена при регистрации.",
                )
                return redirect("users:login")
            if not user.is_active:
                messages.error(
                    request, "Ваш аккаунт заблокирован. Обратитесь к администратору."
                )
                return redirect("users:login")
            login(request, user)
            messages.success(request, f"Добро пожаловать, {user.email}!")
            return redirect("mailing:home")
    else:
        form = LoginForm()
    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    logout(request)
    messages.info(request, "Вы вышли из системы")
    return redirect("users:login")


@login_required
def profile_view(request):
    return render(request, "users/profile.html", {"user": request.user})


@login_required
def profile_edit_view(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Профиль успешно обновлен!")
            return redirect("users:profile")
    else:
        form = ProfileForm(instance=request.user)
    return render(request, "users/profile_edit.html", {"form": form})


# ========== Восстановление пароля ==========


class CustomPasswordResetView(PasswordResetView):
    form_class = CustomPasswordResetForm
    template_name = "users/password_reset.html"
    email_template_name = "users/emails/password_reset_email.html"
    subject_template_name = "users/emails/password_reset_subject.txt"
    success_url = reverse_lazy("users:password_reset_done")


class CustomPasswordResetDoneView(PasswordResetDoneView):
    template_name = "users/password_reset_done.html"


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    form_class = CustomSetPasswordForm
    template_name = "users/password_reset_confirm.html"
    success_url = reverse_lazy("users:password_reset_complete")


class CustomPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "users/password_reset_complete.html"


# ========== Управление пользователями (только для менеджеров) ==========


@login_required
def user_list_view(request):
    if not request.user.is_manager and not request.user.is_superuser:
        messages.error(request, "У вас нет прав для просмотра этой страницы")
        return redirect("mailing:home")

    users = User.objects.all()
    return render(request, "users/user_list.html", {"users": users})


@login_required
def user_block_view(request, pk):
    if not request.user.is_manager and not request.user.is_superuser:
        messages.error(request, "У вас нет прав для этого действия")
        return redirect("mailing:home")

    user = get_object_or_404(User, pk=pk)
    user.block()
    messages.success(request, f"Пользователь {user.email} заблокирован")
    return redirect("users:user_list")


@login_required
def user_unblock_view(request, pk):
    if not request.user.is_manager and not request.user.is_superuser:
        messages.error(request, "У вас нет прав для этого действия")
        return redirect("mailing:home")

    user = get_object_or_404(User, pk=pk)
    user.unblock()
    messages.success(request, f"Пользователь {user.email} разблокирован")
    return redirect("users:user_list")
