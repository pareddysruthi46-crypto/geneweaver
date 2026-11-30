"""Safe structured logging configuration for GeneWeaver."""

import json
import logging
from datetime import datetime, timezone


class StructuredFormatter(logging.Formatter):
    """Format log records as structured JSON."""

    def format(self, record):
        data = {
            "timestamp": datetime.fromtimestamp(
                record.created, timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
        }

        request_id = getattr(record, "request_id", None)
        if request_id:
            data["request_id"] = str(request_id)[:128]

        error_code = getattr(record, "error_code", None)
        if error_code:
            data["error_code"] = str(error_code)[:64]

        return json.dumps(data)


def configure_logging(level=logging.INFO):
    """Configure application logging without sensitive payloads."""

    logger = logging.getLogger("geneweaver")
    logger.setLevel(level)
    logger.propagate = False

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(StructuredFormatter())
        logger.addHandler(handler)

    return logger


logger = configure_logging()
