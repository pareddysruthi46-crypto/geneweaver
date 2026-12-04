"""Integrated FASTA parsing, validation, alignment, scoring and ranking."""

from dataclasses import asdict

from alignment.baseline import match_guide_to_target
from alignment.fasta import read_fasta
from alignment.ranking import rank_alignment_candidates
from backend.errors import RequestValidationError
from backend.schemas import AnalysisRequest, AppConfig
from backend.output import write_json_output
from backend.validation import validate_analysis_request


def run_fasta_workflow(guide_path, target_path, config=None, output_dir=None):
    """Run the complete analysis workflow using FASTA input files."""

    config = config or AppConfig()

    guide_records = read_fasta(guide_path)
    target_records = read_fasta(target_path)

    if len(guide_records) != 1:
        raise ValueError("Guide FASTA must contain exactly one record.")

    guide = guide_records[0]
    results = []
    candidates = []
    failed = 0

    for target in target_records:
        try:
            request = AnalysisRequest(
                guide_sequence=guide.sequence,
                target_sequence=target.sequence,
            )

            validated = validate_analysis_request(request, config)

            alignment = match_guide_to_target(
                validated.guide_sequence,
                validated.target_sequence,
                match_score=validated.match_score,
                mismatch_score=validated.mismatch_score,
                minimum_score=validated.minimum_score,
                target_id=target.record_id,
            )

            candidates.append((target.record_id, alignment))

        except RequestValidationError as exc:
            failed += 1
            results.append({
                "record_id": target.record_id,
                "success": False,
                "result": None,
                "errors": [
                    {
                        "code": error.code,
                        "message": error.message,
                        "field": error.field,
                    }
                    for error in exc.errors
                ],
            })

        except ValueError as exc:
            failed += 1
            results.append({
                "record_id": target.record_id,
                "success": False,
                "result": None,
                "errors": [str(exc)],
            })

    ranked = rank_alignment_candidates(
        [alignment for _, alignment in candidates]
    )

    rank_lookup = {
        id(alignment): position
        for position, alignment in enumerate(ranked, start=1)
    }

    for record_id, alignment in candidates:
        results.append({
            "record_id": record_id,
            "success": True,
            "rank": rank_lookup[id(alignment)],
            "result": asdict(alignment),
            "errors": [],
        })

    results.sort(
        key=lambda item: (
            item.get("rank", float("inf")),
            item["record_id"],
        )
    )

    succeeded = len(candidates)

    response = {
        "success": failed == 0,
        "message": (
            "FASTA analysis completed successfully."
            if failed == 0
            else "FASTA analysis completed with errors."
        ),
        "guide_record_id": guide.record_id,
        "total": len(target_records),
        "succeeded": succeeded,
        "failed": failed,
        "results": results,
    }

    if output_dir is not None:
        output_path = write_json_output(response, output_dir)
        response["output_file"] = str(output_path)

    return response
