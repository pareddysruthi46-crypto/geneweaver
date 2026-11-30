"""Centralized exception handling with safe client-facing errors."""

from backend.errors import (
    ErrorDetail,
    ErrorResponse,
    RequestValidationError,
)
from backend.logging_config import logger


def handle_exception(exc, request_id=None):
    """Convert exceptions into safe, structured application responses."""

    if isinstance(exc, RequestValidationError):
        logger.warning(
            "Request validation failed",
            extra={
                "request_id": request_id,
                "error_code": "REQUEST_VALIDATION_ERROR",
            },
        )

        safe_errors = [
            ErrorDetail(
                code=error.code,
                message="Invalid value for this field.",
                field=error.field,
            )
            for error in exc.errors
        ]

        return ErrorResponse(
            message="Request validation failed.",
            errors=safe_errors,
            request_id=request_id,
        )

    if isinstance(exc, ValueError):
        original_message = str(exc).lower()

        if "below the minimum" in original_message:
            safe_message = "Alignment score is below the minimum required."
        elif "longer than target" in original_message:
            safe_message = "Guide sequence cannot be longer than target sequence."
        else:
            safe_message = "Sequence alignment could not be completed."

        logger.warning(
            "Sequence analysis rejected",
            extra={
                "request_id": request_id,
                "error_code": "ALIGNMENT_ERROR",
            },
        )

        return ErrorResponse(
            message="Sequence analysis failed.",
            errors=[
                ErrorDetail(
                    code="ALIGNMENT_ERROR",
                    message=safe_message,
                    field="guide_sequence",
                )
            ],
            request_id=request_id,
        )

    logger.error(
        "Unexpected application error",
        extra={
            "request_id": request_id,
            "error_code": "INTERNAL_ERROR",
        },
    )

    return ErrorResponse(
        message="An internal error occurred.",
        errors=[
            ErrorDetail(
                code="INTERNAL_ERROR",
                message="The request could not be completed.",
            )
        ],
        request_id=request_id,
    )

