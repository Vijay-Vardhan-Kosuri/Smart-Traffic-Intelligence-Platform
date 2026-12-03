"""Report formatting helpers for metadata headers and provenance watermarks."""
from django.utils import timezone


def build_report_metadata_footer(city_name: str, report_type: str) -> dict:
    return {
        "city": city_name,
        "report_type": report_type,
        "generated_at_ist": timezone.localtime(timezone.now()).strftime("%Y-%m-%d %H:%M IST"),
        "provenance_notice": "Includes clearly labeled calibrated demonstration & OpenStreetMap network records.",
    }
