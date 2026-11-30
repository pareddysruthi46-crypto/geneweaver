import unittest

from alignment.baseline import match_guide_to_targets
from alignment.ranking import (
    filter_alignment_candidates,
    rank_alignment_candidates,
)


class TestAlignmentRanking(unittest.TestCase):

    def setUp(self):
        self.candidates = match_guide_to_targets(
            "ATGC",
            ["ATGA", "ATGC", "TTTT", "ATGT"],
        )

    def test_candidates_are_ranked_by_weighted_score(self):
        ranked = rank_alignment_candidates(self.candidates)

        self.assertEqual(ranked[0].alignment_score, 4.0)
        self.assertEqual(ranked[0].mismatches, 0)

    def test_fewer_mismatches_win_when_scores_are_equal(self):
        ranked = rank_alignment_candidates(self.candidates)

        self.assertEqual(ranked[0].target_sequence, "ATGC")

    def test_ranking_does_not_modify_input(self):
        original = list(self.candidates)

        rank_alignment_candidates(self.candidates)

        self.assertEqual(self.candidates, original)

    def test_filter_by_minimum_score(self):
        filtered = filter_alignment_candidates(
            self.candidates,
            minimum_score=3,
        )

        self.assertTrue(
            all(item.alignment_score >= 3 for item in filtered)
        )

    def test_filter_by_maximum_mismatches(self):
        filtered = filter_alignment_candidates(
            self.candidates,
            maximum_mismatches=1,
        )

        self.assertTrue(
            all(item.mismatches <= 1 for item in filtered)
        )

    def test_filter_by_both_criteria(self):
        filtered = filter_alignment_candidates(
            self.candidates,
            minimum_score=3,
            maximum_mismatches=1,
        )

        self.assertTrue(
            all(
                item.alignment_score >= 3 and item.mismatches <= 1
                for item in filtered
            )
        )

    def test_empty_candidates_return_empty_list(self):
        self.assertEqual(rank_alignment_candidates([]), [])
        self.assertEqual(filter_alignment_candidates([]), [])

    def test_invalid_candidate_collection_is_rejected(self):
        with self.assertRaises(ValueError):
            rank_alignment_candidates("invalid")

    def test_invalid_mismatch_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            filter_alignment_candidates(
                self.candidates,
                maximum_mismatches=-1,
            )


if __name__ == "__main__":
    unittest.main()
