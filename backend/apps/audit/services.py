from apps.audit.models import AuditLog


def get_client_ip(request):
    if not request:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_audit_event(
    *,
    action_type,
    module,
    description,
    actor=None,
    request=None,
    target_type="",
    target_id="",
    metadata=None,
    status="success",
):
    resolved_actor = actor or (
        request.user if request and getattr(request, "user", None) and request.user.is_authenticated else None
    )
    AuditLog.objects.create(
        actor=resolved_actor,
        actor_username=resolved_actor.username if resolved_actor else "anonymous",
        actor_role=(
            resolved_actor.role.slug
            if resolved_actor and getattr(resolved_actor, "role", None)
            else ""
        ),
        action_type=action_type,
        module=module,
        target_type=target_type,
        target_id=str(target_id) if target_id else "",
        description=description,
        metadata_json=metadata or {},
        ip_address=get_client_ip(request),
        status=status,
    )
