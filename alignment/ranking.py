"""Rank and filter candidate sequence alignments."""

import math

from alignment.models import AlignmentResult


def _validate_candidates(
    candidates: list[AlignmentResult] | tuple[AlignmentResult, ...],
) -> list[AlignmentResult] | tuple[AlignmentResult, ...]:
    """Validate candidate alignment results and their ranking fields.

    Raises:
        ValueError: If candidates or required ranking values are invalid.
    """
    if not isinstance(candidates, (list, tuple)):
        raise ValueError("candidates must be a list or tuple.")

    for candidate in candidates:
        if not isinstance(candidate, AlignmentResult):
            raise ValueError(
                "Every candidate must be an AlignmentResult."
            )

        if candidate.alignment_score is None:
            raise ValueError("Candidate alignment_score is required.")

        if candidate.mismatches is None:
            raise ValueError("Candidate mismatches is required.")

        if candidate.score is None:
            raise ValueError(
                "Candidate percentage identity score is required."
            )

        for name, value in (
            ("alignment_score", candidate.alignment_score),
            ("score", candidate.score),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ValueError(f"Candidate {name} must be finite.")

        if (
            isinstance(candidate.mismatches, bool)
            or not isinstance(candidate.mismatches, int)
            or candidate.mismatches < 0
        ):
            raise ValueError(
                "Candidate mismatches must be a non-negative integer."
            )

    return candidates


def rank_alignment_candidates(
    candidates: list[AlignmentResult] | tuple[AlignmentResult, ...],
) -> list[AlignmentResult]:
    """Sort alignment candidates from best to worst.

    Ranking priority:
        1. Higher weighted alignment score.
        2. Fewer mismatches.
        3. Higher percentage identity.
        4. Earlier target start position.

    The input collection is not modified.

    Args:
        candidates: Alignment results to rank.

    Returns:
        A new list containing the ranked alignment results.

    Raises:
        ValueError: If candidate records or ranking fields are invalid.
    """
    _validate_candidates(candidates)

    return sorted(
        candidates,
        key=lambda candidate: (
            -candidate.alignment_score,
            candidate.mismatches,
            -candidate.score,
            (
                candidate.start_position
                if candidate.start_position is not None
                else float("inf")
            ),
        ),
    )


def filter_alignment_candidates(
    candidates: list[AlignmentResult] | tuple[AlignmentResult, ...],
    minimum_score: float | None = None,
    maximum_mismatches: int | None = None,
) -> list[AlignmentResult]:
    """Filter candidates by score and mismatch limits, then rank them.

    Args:
        candidates: Alignment results to filter.
        minimum_score: Optional minimum weighted alignment score.
        maximum_mismatches: Optional maximum allowed mismatch count.

    Returns:
        A new list of qualifying candidates in ranking order.

    Raises:
        ValueError: If candidates or filter thresholds are invalid.
    """
    _validate_candidates(candidates)

    if minimum_score is not None:
        if (
            isinstance(minimum_score, bool)
            or not isinstance(minimum_score, (int, float))
            or not math.isfinite(minimum_score)
        ):
            raise ValueError("minimum_score must be a finite number.")

    if maximum_mismatches is not None:
        if (
            isinstance(maximum_mismatches, bool)
            or not isinstance(maximum_mismatches, int)
            or maximum_mismatches < 0
        ):
            raise ValueError(
                "maximum_mismatches must be a non-negative integer."
            )

    filtered = [
        candidate
        for candidate in candidates
        if (
            minimum_score is None
            or candidate.alignment_score >= minimum_score
        )
        and (
            maximum_mismatches is None
            or candidate.mismatches <= maximum_mismatches
        )
    ]

    return rank_alignment_candidates(filtered)
