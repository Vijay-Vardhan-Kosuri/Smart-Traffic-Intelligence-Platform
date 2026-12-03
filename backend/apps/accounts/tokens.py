"""Token lifetime helpers for account recovery workflows."""
from datetime import timedelta
from django.utils import timezone

PASSWORD_RESET_TTL_HOURS = 1


def compute_reset_expiry():
    return timezone.now() + timedelta(hours=PASSWORD_RESET_TTL_HOURS)
