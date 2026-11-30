# Backend Structured Logging and Exception Handling

## Logging

GeneWeaver uses structured JSON logs with timestamp, severity,
logger name, event name, request ID and optional error code.

## Sensitive data protection

- DNA sequences are not included in application log messages.
- Request payloads are not logged.
- Exception messages and stack traces are not exposed in logs.
- Unexpected exceptions return a generic client-facing message.
- Request IDs are limited to 128 characters in logs.

## Central exception handling

The backend central handler processes:

1. RequestValidationError
2. ValueError
3. Unexpected exceptions

It returns safe AnalysisResponse objects and uses appropriate
application log severity.

## Testing

Run:

    python -m unittest tests.test_backend_logging -v

Run the complete test suite:

    python -m unittest discover -s tests -v
