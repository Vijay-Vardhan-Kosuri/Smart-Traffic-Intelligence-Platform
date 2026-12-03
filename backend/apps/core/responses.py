"""Consistent JSON envelope helpers for non-paginated API endpoints."""
from rest_framework.response import Response


def build_api_response(data: dict, status_code: int = 200) -> Response:
    return Response({"success": True, **data}, status=status_code)
