from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        detail = response.data
        if isinstance(detail, dict) and "detail" in detail:
            message = str(detail["detail"])
        elif isinstance(detail, list) and detail:
            message = str(detail[0])
        else:
            message = "Request validation failed."
        response.data = {
            "error": True,
            "message": message,
            "details": detail,
            "status_code": response.status_code,
        }
        return response

    logger.exception("Unhandled API exception", exc_info=exc)
    return Response(
        {
            "error": True,
            "message": "An internal server error occurred.",
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
