from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    """Malformed client input (e.g. non-numeric ids) must be a 400, never a 500."""
    resp = exception_handler(exc, context)
    if resp is None and isinstance(exc, (ValueError, TypeError, DjangoValidationError)):
        return Response({"detail": "Invalid input."}, status=400)
    return resp
