"""Rank and filter alignment candidates using documented criteria."""

import math

from alignment.models import AlignmentResult


def _validate_candidates(candidates):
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
            raise ValueError("Candidate percentage identity score is required.")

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
            raise ValueError("Candidate mismatches must be a non-negative integer.")

    return candidates


def rank_alignment_candidates(candidates):
    """Rank by weighted score, fewer mismatches, then identity.

    Ties are resolved using the earlier target start position.
    The input collection is not modified.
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
    candidates,
    minimum_score=None,
    maximum_mismatches=None,
):
    """Filter candidates by minimum weighted score and mismatch limit."""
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
