from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from apps.accounts.views import (
    LoginView,
    RegisterView,
    LogoutView,
    MeProfileView,
    ForgotPasswordView,
    ResetPasswordView,
    UserManagementViewSet,
    RoleManagementViewSet,
    PermissionListView,
    UserNotificationViewSet,
)

router = DefaultRouter()
router.register("users", UserManagementViewSet, basename="users")
router.register("roles", RoleManagementViewSet, basename="roles")
router.register("notifications", UserNotificationViewSet, basename="notifications")

urlpatterns = [
    path("login/", LoginView.as_view(), name="auth-login"),
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("me/", MeProfileView.as_view(), name="auth-me"),
    path("forgot-password/", ForgotPasswordView.as_view(), name="auth-forgot-password"),
    path("reset-password/", ResetPasswordView.as_view(), name="auth-reset-password"),
    path("permissions/", PermissionListView.as_view(), name="permissions-list"),
    path("", include(router.urls)),
]
