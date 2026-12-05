from unittest.mock import patch

import pytest

from alignment.baseline import match_guide_to_target
from backend.adapters import align_sequences


def test_cpu_adapter_matches_baseline_result():
    actual = align_sequences(
        "ATGC",
        "TTATGCAA",
        use_acceleration=False,
        target_id="target_1",
    )
    expected = match_guide_to_target(
        "ATGC",
        "TTATGCAA",
        target_id="target_1",
    )

    assert actual == expected


def test_accelerated_adapter_preserves_alignment_metadata():
    accelerated_result = {
        "start_position": 2,
        "matches": 4,
    }

    with patch(
        "backend.adapters.compare_sequence_windows",
        return_value=accelerated_result,
    ) as compare:
        result = align_sequences(
            "ATGC",
            "TTATGCAA",
            match_score=2,
            mismatch_score=-1,
            target_id="target_42",
            verify_reference=True,
            batch_size=2,
        )

    compare.assert_called_once_with(
        "ATGC",
        "TTATGCAA",
        verify_reference=True,
        batch_size=2,
    )
    assert result.target_id == "target_42"
    assert result.start_position == 2
    assert result.end_position == 5
    assert result.matches == 4
    assert result.mismatches == 0
    assert result.alignment_score == 8
    assert "4 matches" in result.scoring_explanation


def test_nonstandard_weight_order_uses_cpu_baseline():
    with patch("backend.adapters.compare_sequence_windows") as compare:
        result = align_sequences(
            "ATGC",
            "TTATGCAA",
            match_score=0,
            mismatch_score=2,
        )

    compare.assert_not_called()
    assert result == match_guide_to_target(
        "ATGC",
        "TTATGCAA",
        match_score=0,
        mismatch_score=2,
    )


def test_accelerated_adapter_rejects_minimum_score_failure():
    with patch(
        "backend.adapters.compare_sequence_windows",
        return_value={"start_position": 0, "matches": 2},
    ):
        with pytest.raises(ValueError, match="below the minimum"):
            align_sequences(
                "ATGC",
                "ATTT",
                match_score=1,
                mismatch_score=0,
                minimum_score=3,
            )


def test_accelerated_adapter_rejects_invalid_batch_size():
    with pytest.raises(ValueError, match="Batch size"):
        align_sequences(
            "ATGC",
            "ATGCAA",
            batch_size=0,
        )


def test_accelerated_adapter_preserves_cpu_fallback_result():
    with patch(
        "backend.adapters.compare_sequence_windows",
        return_value={
            "start_position": 1,
            "matches": 4,
            "execution_device": "CPU",
        },
    ):
        result = align_sequences("ATGC", "TATGCA")

    expected = match_guide_to_target("ATGC", "TATGCA")
    assert result == expected
