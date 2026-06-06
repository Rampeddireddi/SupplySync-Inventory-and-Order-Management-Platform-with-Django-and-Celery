"""
Custom exception handler and exception classes for SupplySync.
All API errors are returned in a unified format.
"""
import logging
from datetime import datetime, timezone

from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Custom exception handler that returns all errors in a unified format.

    Response format:
    {
        "timestamp": "2025-07-15T10:30:00.000Z",
        "status": 400,
        "error_code": "VALIDATION_FAILED",
        "message": "string",
        "path": "/api/v1/products/",
        "errors": []
    }
    """
    # Call DRF's default handler to get the default response
    response = exception_handler(exc, context)

    if response is None:
        # Unhandled exception - return 500
        logger.exception("Unhandled exception: %s", exc)
        return Response(
            {
                "timestamp": datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z',
                "status": 500,
                "error_code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred.",
                "path": _get_path(context),
                "errors": [],
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'
    http_status = response.status_code
    path = _get_path(context)

    # Determine error_code and message
    if isinstance(exc, ValidationError):
        error_code = 'VALIDATION_FAILED'
        message = 'Input validation failed.'
        errors = _parse_validation_errors(exc.detail)
    elif isinstance(exc, APIException):
        error_code = exc.default_code.upper() if hasattr(exc, 'default_code') else 'API_ERROR'
        # Use the code from the exception detail if available
        if hasattr(exc, 'detail') and isinstance(exc.detail, dict) and 'error_code' in exc.detail:
            error_code = exc.detail['error_code']
            message = exc.detail.get('message', str(exc.detail))
        elif hasattr(exc, 'detail') and isinstance(exc.detail, str):
            message = exc.detail
        else:
            message = str(exc.detail) if exc.detail else exc.default_detail
        errors = []
    else:
        error_code = 'UNKNOWN_ERROR'
        message = str(exc)
        errors = []

    unified_response = {
        "timestamp": timestamp,
        "status": http_status,
        "error_code": error_code,
        "message": message,
        "path": path,
        "errors": errors,
    }

    return Response(unified_response, status=http_status)


def _get_path(context):
    """Extract request path from exception context."""
    try:
        return context['request'].path
    except (KeyError, AttributeError):
        return ''


def _parse_validation_errors(detail):
    """Convert DRF validation error detail into list of {field, message} objects."""
    errors = []
    if isinstance(detail, dict):
        for field, messages in detail.items():
            if isinstance(messages, list):
                for msg in messages:
                    errors.append({'field': field, 'message': str(msg)})
            elif isinstance(messages, dict):
                # Nested errors
                for sub_field, sub_messages in messages.items():
                    if isinstance(sub_messages, list):
                        for msg in sub_messages:
                            errors.append({'field': f'{field}.{sub_field}', 'message': str(msg)})
            else:
                errors.append({'field': field, 'message': str(messages)})
    elif isinstance(detail, list):
        for msg in detail:
            errors.append({'field': 'non_field_errors', 'message': str(msg)})
    else:
        errors.append({'field': 'non_field_errors', 'message': str(detail)})
    return errors


# ─── Custom Exception Classes ────────────────────────────────────────────────

class ResourceNotFoundException(APIException):
    status_code = 404
    default_code = 'RESOURCE_NOT_FOUND'
    default_detail = 'The requested resource was not found.'

    def __init__(self, detail=None, code=None):
        super().__init__(detail or self.default_detail, code)


class DuplicateResourceException(APIException):
    status_code = 409
    default_code = 'DUPLICATE_RESOURCE'
    default_detail = 'A resource with this identifier already exists.'

    def __init__(self, detail=None, code=None):
        super().__init__(detail or self.default_detail, code)


class InsufficientInventoryException(APIException):
    status_code = 422
    default_code = 'INSUFFICIENT_INVENTORY'
    default_detail = 'Insufficient inventory to complete the operation.'

    def __init__(self, detail=None, code=None):
        super().__init__(detail or self.default_detail, code)


class InvalidOperationException(APIException):
    status_code = 422
    default_code = 'INVALID_OPERATION'
    default_detail = 'This operation is not valid in the current state.'

    def __init__(self, detail=None, code=None):
        super().__init__(detail or self.default_detail, code)
