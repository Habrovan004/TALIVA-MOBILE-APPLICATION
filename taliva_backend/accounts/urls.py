from django.urls import path

from .views import (
    SafeTokenRefreshView,
    activation_confirm,
    activation_resend,
    change_role,
    current_user,
    deactivate_account,
    login_view,
    logout_view,
    mobile_token_logout,
    mobile_token_obtain,
    password_reset_confirm,
    password_reset_request,
    promote_admin_role,
    reactivate_account,
    register,
)

urlpatterns = [
    path("auth/register/", register, name="auth-register"),
    path("auth/login/", login_view, name="auth-login"),
    path("auth/logout/", logout_view, name="auth-logout"),
    path("auth/me/", current_user, name="auth-me"),
    path("auth/deactivate/", deactivate_account, name="auth-deactivate"),
    path("auth/reactivate/", reactivate_account, name="auth-reactivate"),
    path("auth/roles/change/", change_role, name="auth-role-change"),
    path("auth/admin-roles/promote/", promote_admin_role, name="auth-admin-role-promote"),
    path("auth/activate/", activation_confirm, name="auth-activate"),
    path("auth/activate/resend/", activation_resend, name="auth-activate-resend"),
    path("auth/password-reset/", password_reset_request, name="password-reset-request"),
    path("auth/password-reset/confirm/", password_reset_confirm, name="password-reset-confirm"),
    path("auth/mobile/token/", mobile_token_obtain, name="mobile-token"),
    path("auth/mobile/token/refresh/", SafeTokenRefreshView.as_view(), name="mobile-token-refresh"),
    path("auth/mobile/token/logout/", mobile_token_logout, name="mobile-token-logout"),
]
