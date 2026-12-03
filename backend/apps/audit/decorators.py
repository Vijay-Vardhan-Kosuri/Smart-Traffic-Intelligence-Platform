"""Decorator and context utilities for standardized security audit logging."""
from functools import wraps
from apps.audit.services import log_audit_event


def audit_action(action_type: str, module: str, target_type: str = ""):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(self, request, *args, **kwargs):
            response = view_func(self, request, *args, **kwargs)
            if 200 <= getattr(response, "status_code", 500) < 300:
                log_audit_event(
                    action_type=action_type,
                    module=module,
                    description=f"Executed {action_type} via {view_func.__name__}.",
                    actor=request.user if getattr(request, "user", None) and request.user.is_authenticated else None,
                    request=request,
                    target_type=target_type,
                )
            return response

        return wrapper

    return decorator
