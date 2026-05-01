from django.urls import path
from . import views

app_name = "users"

urlpatterns = [
    # Регистрация и подтверждение email
    path("register/", views.register_view, name="register"),
    path(
        "verify-email/<int:user_id>/<str:token>/",
        views.verify_email_view,
        name="verify_email",
    ),
    # Вход/выход
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    # Профиль
    path("profile/", views.profile_view, name="profile"),
    path("profile/edit/", views.profile_edit_view, name="profile_edit"),
    # Восстановление пароля
    path(
        "password-reset/",
        views.CustomPasswordResetView.as_view(),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        views.CustomPasswordResetDoneView.as_view(),
        name="password_reset_done",
    ),
    path(
        "reset-password/<uidb64>/<token>/",
        views.CustomPasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "reset-password/complete/",
        views.CustomPasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),
    # Управление пользователями
    path("", views.user_list_view, name="user_list"),
    path("<int:pk>/block/", views.user_block_view, name="user_block"),
    path("<int:pk>/unblock/", views.user_unblock_view, name="user_unblock"),
]
