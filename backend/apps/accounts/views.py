import secrets
from datetime import timedelta
from django.utils import timezone
from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import (
    User,
    Role,
    Permission,
    RolePermission,
    UserRoleAssignment,
    PasswordResetToken,
    UserNotification,
)
from apps.accounts.serializers import (
    LoginSerializer,
    PublicRegisterSerializer,
    UserSummarySerializer,
    AdminUserCreateSerializer,
    RoleSerializer,
    PermissionSerializer,
    UserNotificationSerializer,
)
from apps.core.permissions import HasPlatformPermission, IsSuperAdmin
from apps.audit.services import log_audit_event, get_client_ip


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        user.last_login = timezone.now()
        user.last_login_ip = get_client_ip(request)
        user.save(update_fields=["last_login", "last_login_ip"])

        refresh = RefreshToken.for_user(user)
        log_audit_event(
            action_type="USER_LOGIN",
            module="accounts",
            description=f"User {user.username} logged in successfully.",
            actor=user,
            request=request,
            target_type="User",
            target_id=user.id,
        )
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSummarySerializer(user).data,
            }
        )


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PublicRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        log_audit_event(
            action_type="USER_REGISTER",
            module="accounts",
            description=f"Public user {user.username} registered.",
            actor=user,
            request=request,
            target_type="User",
            target_id=user.id,
        )
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSummarySerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                pass
        log_audit_event(
            action_type="USER_LOGOUT",
            module="accounts",
            description=f"User {request.user.username} logged out.",
            actor=request.user,
            request=request,
            target_type="User",
            target_id=request.user.id,
        )
        return Response({"message": "Logged out successfully."})


class MeProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSummarySerializer(request.user).data)

    def patch(self, request):
        allowed = ["full_name", "phone", "department"]
        for field in allowed:
            if field in request.data:
                setattr(request.user, field, request.data[field])
        request.user.save()
        log_audit_event(
            action_type="PROFILE_UPDATED",
            module="accounts",
            description=f"User {request.user.username} updated their profile.",
            actor=request.user,
            request=request,
            target_type="User",
            target_id=request.user.id,
        )
        return Response(UserSummarySerializer(request.user).data)


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = (request.data.get("email") or "").strip()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        token_value = None
        if user:
            token_value = secrets.token_urlsafe(32)
            PasswordResetToken.objects.create(
                user=user,
                token=token_value,
                expires_at=timezone.now() + timedelta(hours=1),
            )
            log_audit_event(
                action_type="PASSWORD_RESET_REQUESTED",
                module="accounts",
                description=f"Password reset token issued for {user.username}.",
                actor=user,
                request=request,
                target_type="User",
                target_id=user.id,
            )
        return Response(
            {
                "message": "If an active account matches that email, a password reset token has been generated.",
                "dev_reset_token": token_value,
            }
        )


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token_value = request.data.get("token", "")
        new_password = request.data.get("new_password", "")
        if len(new_password) < 8:
            return Response(
                {"message": "Password must be at least 8 characters long."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        reset_obj = PasswordResetToken.objects.filter(token=token_value).select_related("user").first()
        if not reset_obj or not reset_obj.is_valid():
            return Response(
                {"message": "Invalid or expired password reset token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = reset_obj.user
        user.set_password(new_password)
        user.save()
        reset_obj.used_at = timezone.now()
        reset_obj.save(update_fields=["used_at"])
        log_audit_event(
            action_type="PASSWORD_RESET_COMPLETED",
            module="accounts",
            description=f"Password reset completed for {user.username}.",
            actor=user,
            request=request,
            target_type="User",
            target_id=user.id,
        )
        return Response({"message": "Password reset successfully. You can now sign in."})


class UserManagementViewSet(viewsets.ModelViewSet):
    queryset = User.objects.select_related("role").all()
    permission_classes = [IsAuthenticated, HasPlatformPermission]
    required_permissions_by_method = {
        "GET": "users.view",
        "POST": "users.manage",
        "PUT": "users.manage",
        "PATCH": "users.manage",
        "DELETE": "users.manage",
    }
    search_fields = ["username", "email", "full_name", "department", "assigned_zone"]
    filterset_fields = ["is_active", "role__slug"]

    def get_serializer_class(self):
        if self.action == "create":
            return AdminUserCreateSerializer
        return UserSummarySerializer

    def create(self, request, *args, **kwargs):
        serializer = AdminUserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        UserRoleAssignment.objects.create(
            user=user,
            role=user.role,
            assigned_by=request.user,
            notes="Initial user creation",
        )
        log_audit_event(
            action_type="USER_CREATED",
            module="accounts",
            description=f"Super Admin created user {user.username} with role {user.role.slug}.",
            actor=request.user,
            request=request,
            target_type="User",
            target_id=user.id,
        )
        return Response(UserSummarySerializer(user).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        old_role_id = instance.role_id
        for field in ["full_name", "email", "phone", "department", "assigned_zone", "is_active"]:
            if field in request.data:
                if field == "is_active" and instance.id == request.user.id and not request.data[field]:
                    return Response(
                        {"message": "You cannot deactivate your own active Super Admin session."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                setattr(instance, field, request.data[field])
        if "role_id" in request.data:
            new_role = Role.objects.filter(id=request.data["role_id"]).first()
            if not new_role:
                return Response({"message": "Invalid role_id."}, status=status.HTTP_400_BAD_REQUEST)
            instance.role = new_role
        instance.save()

        if instance.role_id != old_role_id and instance.role:
            UserRoleAssignment.objects.create(
                user=instance,
                role=instance.role,
                assigned_by=request.user,
                notes=request.data.get("notes", "Role updated by Super Admin"),
            )
            log_audit_event(
                action_type="ROLE_ASSIGNED",
                module="accounts",
                description=f"Assigned role {instance.role.slug} to {instance.username}.",
                actor=request.user,
                request=request,
                target_type="User",
                target_id=instance.id,
            )
        else:
            log_audit_event(
                action_type="USER_UPDATED",
                module="accounts",
                description=f"Updated account details for {instance.username}.",
                actor=request.user,
                request=request,
                target_type="User",
                target_id=instance.id,
            )
        return Response(UserSummarySerializer(instance).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.id == request.user.id:
            return Response(
                {"message": "You cannot delete your own account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        username = instance.username
        instance_id = instance.id
        instance.delete()
        log_audit_event(
            action_type="USER_DELETED",
            module="accounts",
            description=f"Deleted user {username}.",
            actor=request.user,
            request=request,
            target_type="User",
            target_id=instance_id,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def officers(self, request):
        officers = User.objects.filter(
            role__slug__in=["traffic_operations_officer", "traffic_control_admin"],
            is_active=True,
        ).select_related("role")
        return Response(
            [
                {
                    "id": u.id,
                    "username": u.username,
                    "full_name": u.full_name,
                    "assigned_zone": u.assigned_zone,
                    "role_name": u.role.name if u.role else "",
                }
                for u in officers
            ]
        )


class RoleManagementViewSet(viewsets.ModelViewSet):
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated, IsSuperAdmin]
    pagination_class = None

    @action(detail=True, methods=["post"])
    def set_permissions(self, request, pk=None):
        role = self.get_object()
        codes = request.data.get("permissions", [])
        perms = Permission.objects.filter(code__in=codes)
        with transaction.atomic():
            RolePermission.objects.filter(role=role).delete()
            RolePermission.objects.bulk_create(
                [RolePermission(role=role, permission=p) for p in perms]
            )
        log_audit_event(
            action_type="ROLE_PERMISSIONS_UPDATED",
            module="accounts",
            description=f"Updated {perms.count()} permissions for role {role.slug}.",
            actor=request.user,
            request=request,
            target_type="Role",
            target_id=role.id,
            metadata={"permissions": list(perms.values_list("code", flat=True))},
        )
        return Response(RoleSerializer(role).data)


class PermissionListView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        perms = Permission.objects.all()
        return Response(PermissionSerializer(perms, many=True).data)


class UserNotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = UserNotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return UserNotification.objects.filter(user=self.request.user)

    @action(detail=False, methods=["post"])
    def mark_all_read(self, request):
        UserNotification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response({"message": "All notifications marked as read."})
