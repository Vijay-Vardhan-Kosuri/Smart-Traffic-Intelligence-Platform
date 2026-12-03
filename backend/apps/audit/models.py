from django.db import models
from django.conf import settings


class AuditLog(models.Model):
    STATUS_CHOICES = [("success", "Success"), ("failure", "Failure"), ("warning", "Warning")]
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    actor_username = models.CharField(max_length=150, blank=True)
    actor_role = models.CharField(max_length=80, blank=True)
    action_type = models.CharField(max_length=80, db_index=True)
    module = models.CharField(max_length=60, db_index=True)
    target_type = models.CharField(max_length=80, blank=True)
    target_id = models.CharField(max_length=80, blank=True)
    description = models.TextField()
    metadata_json = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="success")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "system_audit_logs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["module", "action_type", "-created_at"], name="idx_audit_mod_act_dt"),
        ]

    def __str__(self):
        return f"[{self.created_at}] {self.actor_username or 'system'} - {self.action_type}"


class SystemSetting(models.Model):
    key = models.CharField(max_length=120, unique=True, db_index=True)
    value = models.TextField()
    category = models.CharField(max_length=60, default="general")
    description = models.TextField(blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "system_settings"
        ordering = ["category", "key"]


class APIConfiguration(models.Model):
    name = models.CharField(max_length=120, unique=True)
    provider = models.CharField(max_length=120)
    base_url = models.URLField(blank=True)
    is_enabled = models.BooleanField(default=False)
    rate_limit_per_min = models.PositiveIntegerField(default=60)
    status = models.CharField(max_length=40, default="standby")
    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "api_configurations"
        ordering = ["name"]
