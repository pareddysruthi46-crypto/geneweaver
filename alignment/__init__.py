"""Public API for GeneWeaver sequence alignment components."""

from alignment.baseline import match_guide_to_target, match_guide_to_targets
from alignment.fasta import FastaRecord, parse_fasta, read_fasta
from alignment.models import (
    AlignmentResult,
    GuideSequence,
    SequenceInput,
    TargetSequence,
)
from alignment.preprocessing import (
    preprocess_guide_sequence,
    preprocess_target_sequence,
)
from alignment.ranking import (
    filter_alignment_candidates,
    rank_alignment_candidates,
)
from alignment.validation import validate_dna_sequence

__all__ = [
    "AlignmentResult",
    "FastaRecord",
    "GuideSequence",
    "SequenceInput",
    "TargetSequence",
    "filter_alignment_candidates",
    "match_guide_to_target",
    "match_guide_to_targets",
    "parse_fasta",
    "preprocess_guide_sequence",
    "preprocess_target_sequence",
    "rank_alignment_candidates",
    "read_fasta",
    "validate_dna_sequence",
]
