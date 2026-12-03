from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class Role(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=80, unique=True, db_index=True)
    description = models.TextField(blank=True)
    hierarchy_level = models.PositiveSmallIntegerField(default=10)
    is_system_role = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "rbac_roles"
        ordering = ["hierarchy_level", "name"]

    def __str__(self):
        return self.name


class Permission(models.Model):
    code = models.CharField(max_length=100, unique=True, db_index=True)
    name = models.CharField(max_length=150)
    module = models.CharField(max_length=60, db_index=True)
    action = models.CharField(max_length=60)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "rbac_permissions"
        ordering = ["module", "code"]

    def __str__(self):
        return f"{self.code} ({self.module})"


class RolePermission(models.Model):
    role = models.ForeignKey(
        Role, on_delete=models.CASCADE, related_name="role_permissions"
    )
    permission = models.ForeignKey(
        Permission, on_delete=models.CASCADE, related_name="permission_roles"
    )
    granted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "rbac_role_permissions"
        unique_together = ("role", "permission")

    def __str__(self):
        return f"{self.role.slug} -> {self.permission.code}"


class User(AbstractUser):
    email = models.EmailField(unique=True, db_index=True)
    full_name = models.CharField(max_length=150)
    role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
    )
    phone = models.CharField(max_length=25, blank=True)
    department = models.CharField(max_length=120, blank=True)
    assigned_zone = models.CharField(max_length=120, blank=True)
    is_verified_public = models.BooleanField(default=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    REQUIRED_FIELDS = ["email", "full_name"]

    class Meta:
        db_table = "auth_users"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.username} ({self.role.slug if self.role else 'unassigned'})"

    @property
    def role_slug(self):
        return self.role.slug if self.role else None

    def get_permission_codes(self):
        if self.is_superuser or (self.role and self.role.slug == "super_admin"):
            return list(Permission.objects.values_list("code", flat=True))
        if not self.role:
            return []
        return list(
            self.role.role_permissions.select_related("permission").values_list(
                "permission__code", flat=True
            )
        )


class UserRoleAssignment(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="role_assignments"
    )
    role = models.ForeignKey(
        Role, on_delete=models.CASCADE, related_name="user_assignments"
    )
    assigned_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_roles_made",
    )
    notes = models.CharField(max_length=255, blank=True)
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "rbac_user_role_assignments"
        ordering = ["-assigned_at"]


class PasswordResetToken(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="password_reset_tokens"
    )
    token = models.CharField(max_length=128, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "auth_password_reset_tokens"

    def is_valid(self):
        return self.used_at is None and self.expires_at > timezone.now()


class UserNotification(models.Model):
    SEVERITY_CHOICES = [
        ("info", "Info"),
        ("warning", "Warning"),
        ("critical", "Critical"),
    ]
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="notifications"
    )
    title = models.CharField(max_length=180)
    message = models.TextField()
    category = models.CharField(max_length=60, default="system")
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default="info")
    is_read = models.BooleanField(default=False)
    related_url = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "user_notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_read", "-created_at"], name="idx_notif_user_read_dt"),
        ]
