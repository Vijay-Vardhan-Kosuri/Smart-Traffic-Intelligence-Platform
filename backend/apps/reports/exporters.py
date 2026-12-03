"""Report formatting helpers for metadata headers and provenance watermarks."""
from django.utils import timezone

SUPPORTED_EXPORT_FORMATS = ("pdf", "csv", "xlsx")


def build_report_metadata_footer(city_name: str, report_type: str) -> dict:
    return {
        "city": city_name,
        "report_type": report_type,
        "generated_at_ist": timezone.localtime(timezone.now()).strftime("%Y-%m-%d %H:%M IST"),
        "provenance_notice": "Includes clearly labeled calibrated demonstration & OpenStreetMap network records.",
    }


def is_supported_export_format(fmt: str) -> bool:
    return (fmt or "").lower() in SUPPORTED_EXPORT_FORMATS
