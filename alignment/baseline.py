
"""Simple CPU baseline for configurable guide-to-target matching."""

import math

from alignment.models import AlignmentResult
from alignment.validation import validate_dna_sequence


def _validate_scoring_value(name: str, value: float) -> float:
    """Validate a finite numeric scoring value."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number.")

    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number.")

    return float(value)


def match_guide_to_target(
    guide_sequence: str,
    target_sequence: str,
    match_score: float = 1.0,
    mismatch_score: float = 0.0,
    minimum_score: float = None,
    target_id: str = None,
) -> AlignmentResult:
    """Find the best ungapped guide match using configurable scoring."""

    match_score = _validate_scoring_value("match_score", match_score)
    mismatch_score = _validate_scoring_value(
        "mismatch_score", mismatch_score
    )

    if minimum_score is not None:
        minimum_score = _validate_scoring_value(
            "minimum_score", minimum_score
        )

    guide = validate_dna_sequence(guide_sequence)
    target = validate_dna_sequence(target_sequence)

    if target_id is not None:
        if not isinstance(target_id, str) or not target_id.strip():
            raise ValueError("target_id must be a non-empty string.")

    if len(guide) > len(target):
        raise ValueError(
            "Guide sequence cannot be longer than target sequence."
        )

    bases = "ATGC"
    guide_masks = {base: 0 for base in bases}
    target_masks = {base: 0 for base in bases}

    for index, base in enumerate(guide):
        guide_masks[base] |= 1 << index

    for index, base in enumerate(target):
        target_masks[base] |= 1 << index

    window_count = len(target) - len(guide) + 1
    best_position = 0
    best_matches = -1
    best_alignment_score = None

    for position in range(window_count):
        matches = sum(
            (
                guide_masks[base]
                & (target_masks[base] >> position)
            ).bit_count()
            for base in bases
        )

        mismatches = len(guide) - matches
        weighted_score = (
            matches * match_score + mismatches * mismatch_score
        )

        if (
            best_alignment_score is None
            or weighted_score > best_alignment_score
        ):
            best_alignment_score = weighted_score
            best_matches = matches
            best_position = position

    if (
        minimum_score is not None
        and best_alignment_score < minimum_score
    ):
        raise ValueError(
            f"Best alignment score {best_alignment_score} is below "
            f"the minimum required score {minimum_score}."
        )

    best_target = target[best_position:best_position + len(guide)]
    mismatches = len(guide) - best_matches
    alignment_length = len(guide)
    percentage_identity = (best_matches / alignment_length) * 100
    end_position = best_position + alignment_length - 1

    summary = (
        f"{best_matches} matches, {mismatches} mismatches "
        f"over {alignment_length} bases; "
        f"target positions {best_position}-{end_position}. "
        f"Weighted alignment score: {best_alignment_score}."
    )

    scoring_explanation = (
        f"({best_matches} matches * {match_score}) + "
        f"({mismatches} mismatches * {mismatch_score}) = "
        f"{best_alignment_score}; percentage identity = "
        f"{percentage_identity:.2f}%."
    )

    return AlignmentResult(
        guide_sequence=guide,
        target_sequence=target,
        aligned_guide=guide,
        aligned_target=best_target,
        score=percentage_identity,
        start_position=best_position,
        end_position=end_position,
        matches=best_matches,
        mismatches=mismatches,
        alignment_length=alignment_length,
        summary=summary,
        alignment_score=best_alignment_score,
        match_score=match_score,
        mismatch_score=mismatch_score,
        minimum_score=minimum_score,
        target_id=target_id,
        scoring_explanation=scoring_explanation,
    )


def match_guide_to_targets(
    guide_sequence: str,
    target_sequences: list[str],
    match_score: float = 1.0,
    mismatch_score: float = 0.0,
    minimum_score: float = None,
    target_ids: list[str] = None,
) -> list[AlignmentResult]:
    """Match one guide against multiple targets, preserving input order."""

    if isinstance(target_sequences, (str, bytes)):
        raise ValueError("target_sequences must be a list of DNA sequences.")

    if not isinstance(target_sequences, (list, tuple)):
        raise ValueError("target_sequences must be a list or tuple.")

    if not target_sequences:
        raise ValueError("At least one target sequence is required.")

    if target_ids is not None:
        if isinstance(target_ids, (str, bytes)):
            raise ValueError("target_ids must be a list or tuple.")

        if not isinstance(target_ids, (list, tuple)):
            raise ValueError("target_ids must be a list or tuple.")

        if len(target_ids) != len(target_sequences):
            raise ValueError(
                "target_ids length must match target_sequences length."
            )

        if any(
            not isinstance(item, str) or not item.strip()
            for item in target_ids
        ):
            raise ValueError("Each target_id must be a non-empty string.")

    results = []

    for index, target_sequence in enumerate(target_sequences):
        current_target_id = (
            target_ids[index] if target_ids is not None else None
        )

        result = match_guide_to_target(
            guide_sequence=guide_sequence,
            target_sequence=target_sequence,
            match_score=match_score,
            mismatch_score=mismatch_score,
            minimum_score=minimum_score,
            target_id=current_target_id,
        )

        results.append(result)

    return results
