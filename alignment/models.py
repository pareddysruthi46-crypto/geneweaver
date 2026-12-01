"""Data models used by the GeneWeaver alignment workflow."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class SequenceInput:
    """Store a guide DNA sequence and its target DNA sequence."""

    guide_sequence: str
    target_sequence: str


@dataclass
class AlignmentResult:
    """Store the result and scoring details of a sequence alignment."""

    guide_sequence: str
    target_sequence: str
    aligned_guide: Optional[str] = None
    aligned_target: Optional[str] = None
    score: Optional[float] = None
    start_position: Optional[int] = None
    end_position: Optional[int] = None
    matches: Optional[int] = None
    mismatches: Optional[int] = None
    alignment_length: Optional[int] = None
    summary: Optional[str] = None
    alignment_score: Optional[float] = None
    match_score: Optional[float] = None
    mismatch_score: Optional[float] = None
    minimum_score: Optional[float] = None


@dataclass
class GuideSequence:
    """Represent a validated and preprocessed guide DNA sequence."""

    sequence: str

    @property
    def length(self) -> int:
        """Return the number of bases in the guide sequence."""
        return len(self.sequence)

    @property
    def gc_content(self) -> float:
        """Return the fraction of guide bases that are G or C."""
        return (
            (self.sequence.count("G") + self.sequence.count("C"))
            / self.length
        )


@dataclass
class TargetSequence:
    """Represent a validated and preprocessed target DNA sequence."""

    sequence: str

    @property
    def length(self) -> int:
        """Return the number of bases in the target sequence."""
        return len(self.sequence)

    @property
    def gc_content(self) -> float:
        """Return the fraction of target bases that are G or C."""
        return (
            (self.sequence.count("G") + self.sequence.count("C"))
            / self.length
        )
