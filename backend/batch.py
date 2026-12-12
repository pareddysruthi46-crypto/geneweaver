
"""Batch sequence analysis with per-record progress and error reporting."""

from dataclasses import asdict

from alignment.baseline import match_guide_to_target
from backend.errors import ErrorDetail, RequestValidationError
from backend.schemas import AnalysisRequest, AppConfig
from backend.validation import validate_analysis_request


def analyze_batch(records, progress_callback=None, config=None):
    """Analyze multiple records and return individual results and progress.

    Invalid records are reported individually; processing continues.
    progress_callback, when supplied, receives a progress dictionary
    after each record is completed.
    """
    if not isinstance(records, (list, tuple)):
        raise ValueError("records must be a list or tuple.")

    if not records:
        raise ValueError("At least one record is required.")

    config = config or AppConfig()
    total = len(records)
    results = []
    completed = 0
    failed = 0

    for index, record in enumerate(records, start=1):
        record_id = (
            record.get("record_id") or f"record-{index}"
            if isinstance(record, dict)
            else f"record-{index}"
        )

        try:
            if not isinstance(record, dict):
                raise RequestValidationError([
                    ErrorDetail(
                        code="INVALID_RECORD",
                        message="Each record must be an object.",
                        field="record",
                    )
                ])

            request = AnalysisRequest(
                guide_sequence=record.get("guide_sequence"),
                target_sequence=record.get("target_sequence"),
                algorithm=record.get("algorithm", config.default_algorithm),
                request_id=str(record_id),
                match_score=record.get("match_score"),
                mismatch_score=record.get("mismatch_score"),
                minimum_score=record.get("minimum_score"),
            )

            validated = validate_analysis_request(request, config)

            alignment = match_guide_to_target(
                validated.guide_sequence,
                validated.target_sequence,
                match_score=validated.match_score,
                mismatch_score=validated.mismatch_score,
                minimum_score=validated.minimum_score,
                target_id=str(record_id),
            )

            results.append({
                "record_id": record_id,
                "success": True,
                "result": asdict(alignment),
                "errors": [],
            })

        except RequestValidationError as exc:
            failed += 1
            results.append({
                "record_id": record_id,
                "success": False,
                "result": None,
                "errors": [asdict(error) for error in exc.errors],
            })

        except ValueError as exc:
            failed += 1
            results.append({
                "record_id": record_id,
                "success": False,
                "result": None,
                "errors": [{
                    "code": "ALIGNMENT_ERROR",
                    "message": str(exc),
                    "field": "target_sequence",
                }],
            })

        completed += 1

        if progress_callback is not None:
            progress_callback({
                "total": total,
                "completed": completed,
                "succeeded": completed - failed,
                "failed": failed,
                "percent": round(completed / total * 100, 2),
                "record_id": record_id,
                "status": "failed" if not results[-1]["success"] else "completed",
            })

    return {
        "success": failed == 0,
        "message": (
            "Batch analysis completed successfully."
            if failed == 0
            else "Batch analysis completed with errors."
        ),
        "total": total,
        "completed": completed,
        "succeeded": total - failed,
        "failed": failed,
        "results": results,
}
