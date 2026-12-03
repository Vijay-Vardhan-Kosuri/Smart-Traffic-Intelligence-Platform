"""DRF rate limit presets for anonymous and authenticated platform users."""

DEFAULT_THROTTLE_RATES = {
    "anon": "120/minute",
    "user": "600/minute",
    "ml_train": "15/hour",
}
