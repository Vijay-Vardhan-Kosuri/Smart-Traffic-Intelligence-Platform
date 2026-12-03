"""Upload file validation for CSV and Excel datasets."""
import os

ALLOWED_DATASET_EXTENSIONS = {".csv", ".xlsx", ".xls"}
MAX_DATASET_BYTES = 50 * 1024 * 1024


def validate_dataset_upload(filename: str, size_bytes: int) -> tuple[bool, str]:
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in ALLOWED_DATASET_EXTENSIONS:
        return False, "Unsupported format. Allowed: .csv, .xlsx, .xls"
    if size_bytes <= 0 or size_bytes > MAX_DATASET_BYTES:
        return False, "File size must be between 1 byte and 50 MB."
    return True, ""
