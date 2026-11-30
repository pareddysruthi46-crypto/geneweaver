import json
import logging
import unittest

from backend.logging_config import StructuredFormatter
from backend.exceptions import handle_exception
from backend.errors import ErrorDetail, RequestValidationError


class TestBackendLogging(unittest.TestCase):

    def test_structured_log_is_valid_json(self):
        record = logging.LogRecord(
            "geneweaver", logging.INFO, "", 0,
            "Analysis completed", (), None
        )
        record.request_id = "test-123"

        output = StructuredFormatter().format(record)
        data = json.loads(output)

        self.assertEqual(data["level"], "INFO")
        self.assertEqual(data["event"], "Analysis completed")
        self.assertEqual(data["request_id"], "test-123")

    def test_log_does_not_include_sequence_payload(self):
        record = logging.LogRecord(
            "geneweaver", logging.INFO, "", 0,
            "Sequence analysis completed", (), None
        )
        record.request_id = "safe-id"

        output = StructuredFormatter().format(record)

        self.assertNotIn("ACGTACGT", output)
        self.assertNotIn("guide_sequence", output)


class TestBackendExceptionHandling(unittest.TestCase):

    def test_validation_exception_returns_safe_response(self):
        error = RequestValidationError([
            ErrorDetail(
                code="INVALID_SEQUENCE",
                message="Invalid DNA sequence.",
                field="guide_sequence",
            )
        ])

        response = handle_exception(error, "request-1")

        self.assertFalse(response.success)
        self.assertEqual(response.request_id, "request-1")
        self.assertEqual(
            response.message, "Request validation failed."
        )

    def test_value_error_returns_safe_response(self):
        response = handle_exception(
            ValueError("Sensitive sequence content"),
            "request-2",
        )

        self.assertFalse(response.success)
        self.assertEqual(response.message, "Sequence analysis failed.")
        self.assertNotIn(
            "Sensitive sequence content", str(response.errors)
        )

    def test_unexpected_exception_returns_generic_response(self):
        response = handle_exception(
            RuntimeError("Private internal details"),
            "request-3",
        )

        self.assertFalse(response.success)
        self.assertEqual(
            response.message, "An internal error occurred."
        )
        self.assertNotIn(
            "Private internal details", str(response.errors)
        )


if __name__ == "__main__":
    unittest.main()
