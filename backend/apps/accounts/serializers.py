from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from apps.accounts.models import (
    User,
    Role,
    Permission,
    RolePermission,
    UserRoleAssignment,
    UserNotification,
)


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ["id", "code", "name", "module", "action", "description"]


class RoleSerializer(serializers.ModelSerializer):
    permissions = serializers.SerializerMethodField()
    user_count = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "hierarchy_level",
            "is_system_role",
            "permissions",
            "user_count",
        ]

    def get_permissions(self, obj):
        return list(
            obj.role_permissions.select_related("permission").values_list(
                "permission__code", flat=True
            )
        )

    def get_user_count(self, obj):
        return obj.users.count()


class UserSummarySerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(source="role.name", read_only=True)
    role_slug = serializers.CharField(source="role.slug", read_only=True)
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "full_name",
            "role",
            "role_name",
            "role_slug",
            "phone",
            "department",
            "assigned_zone",
            "is_active",
            "last_login",
            "last_login_ip",
            "created_at",
            "permissions",
        ]

    def get_permissions(self, obj):
        return obj.get_permission_codes()


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        username_or_email = attrs.get("username", "").strip()
        password = attrs.get("password", "")
        user = authenticate(username=username_or_email, password=password)
        if not user and "@" in username_or_email:
            found = User.objects.filter(email__iexact=username_or_email).first()
            if found:
                user = authenticate(username=found.username, password=password)
        if not user:
            raise serializers.ValidationError("Invalid username/email or password.")
        if not user.is_active:
            raise serializers.ValidationError(
                "This account has been deactivated. Contact a Super Admin."
            )
        attrs["user"] = user
        return attrs


class PublicRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "full_name",
            "phone",
            "password",
            "confirm_password",
        ]

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        validate_password(attrs["password"])
        return attrs

    def create(self, validated_data):
        validated_data.pop("confirm_password")
        password = validated_data.pop("password")
        public_role = Role.objects.filter(slug="public_user").first()
        user = User(**validated_data, role=public_role, is_active=True)
        user.set_password(password)
        user.save()
        return user


class AdminUserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    role_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "full_name",
            "phone",
            "department",
            "assigned_zone",
            "is_active",
            "role_id",
            "password",
        ]

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        role_id = validated_data.pop("role_id")
        password = validated_data.pop("password")
        role = Role.objects.get(id=role_id)
        user = User(**validated_data, role=role)
        user.set_password(password)
        user.save()
        return user


class UserNotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserNotification
        fields = [
            "id",
            "title",
            "message",
            "category",
            "severity",
            "is_read",
            "related_url",
            "created_at",
        ]
