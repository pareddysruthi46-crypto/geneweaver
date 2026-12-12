"""Normalize and prepare guide and target DNA sequences."""

from alignment.models import GuideSequence, TargetSequence


def preprocess_guide_sequence(sequence: str) -> GuideSequence:
    """Validate and prepare a guide DNA sequence."""
    return GuideSequence(sequence=sequence)


def preprocess_target_sequence(sequence: str) -> TargetSequence:
    """Validate and prepare a target DNA sequence."""
    return TargetSequence(sequence=sequence)
