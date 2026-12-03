"""Input normalization helpers for user profile updates."""


def normalize_profile_payload(payload: dict) -> dict:
    cleaned = {}
    for field in ("full_name", "phone", "department"):
        if field in payload and isinstance(payload[field], str):
            cleaned[field] = payload[field].strip()
    return cleaned
