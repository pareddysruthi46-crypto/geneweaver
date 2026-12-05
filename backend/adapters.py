"""Common backend adapter for CPU alignment and GPU acceleration."""

import math

from alignment.baseline import match_guide_to_target
from alignment.models import AlignmentResult
from alignment.validation import validate_dna_sequence
from gpu.parallel_windows import compare_sequence_windows


def _validate_score(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number.")
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number.")
    return float(value)


def align_sequences(
    guide_sequence,
    target_sequence,
    match_score=1.0,
    mismatch_score=0.0,
    minimum_score=None,
    target_id=None,
    use_acceleration=True,
    verify_reference=False,
    batch_size=65536,
):
    """Align sequences through one backend call with CPU fallback.

    GPU window comparison is equivalent to weighted scoring only when
    match_score is greater than mismatch_score. Other scoring schemes
    use the CPU reference implementation directly.
    """
    match_score = _validate_score("match_score", match_score)
    mismatch_score = _validate_score("mismatch_score", mismatch_score)

    if minimum_score is not None:
        minimum_score = _validate_score("minimum_score", minimum_score)

    guide = validate_dna_sequence(guide_sequence)
    target = validate_dna_sequence(target_sequence)

    if len(guide) > len(target):
        raise ValueError(
            "Guide sequence cannot be longer than target sequence."
        )

    if not use_acceleration or match_score <= mismatch_score:
        return match_guide_to_target(
            guide,
            target,
            match_score=match_score,
            mismatch_score=mismatch_score,
            minimum_score=minimum_score,
            target_id=target_id,
        )

    accelerated = compare_sequence_windows(
        guide,
        target,
        verify_reference=verify_reference,
        batch_size=batch_size,
    )

    position = accelerated["start_position"]
    aligned_target = target[position:position + len(guide)]
    matches = accelerated["matches"]
    mismatches = len(guide) - matches
    alignment_length = len(guide)
    alignment_score = (
        matches * match_score + mismatches * mismatch_score
    )

    if minimum_score is not None and alignment_score < minimum_score:
        raise ValueError(
            f"Best alignment score {alignment_score} is below "
            f"the minimum required score {minimum_score}."
        )

    percentage_identity = matches / alignment_length * 100
    end_position = position + alignment_length - 1

    summary = (
        f"{matches} matches, {mismatches} mismatches "
        f"over {alignment_length} bases; "
        f"target positions {position}-{end_position}. "
        f"Weighted alignment score: {alignment_score}."
    )
    explanation = (
        f"({matches} matches * {match_score}) + "
        f"({mismatches} mismatches * {mismatch_score}) = "
        f"{alignment_score}; percentage identity = "
        f"{percentage_identity:.2f}%."
    )

    return AlignmentResult(
        guide_sequence=guide,
        target_sequence=target,
        aligned_guide=guide,
        aligned_target=aligned_target,
        score=percentage_identity,
        start_position=position,
        end_position=end_position,
        matches=matches,
        mismatches=mismatches,
        alignment_length=alignment_length,
        summary=summary,
        alignment_score=alignment_score,
        match_score=match_score,
        mismatch_score=mismatch_score,
        minimum_score=minimum_score,
        target_id=target_id,
        scoring_explanation=explanation,
    )
