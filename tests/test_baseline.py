import random
import unittest

from alignment.baseline import match_guide_to_target


class TestBaselineMatching(unittest.TestCase):

    def test_exact_match(self):
        result = match_guide_to_target("ATGC", "TTATGCAA")
        self.assertEqual(result.aligned_guide, "ATGC")
        self.assertEqual(result.aligned_target, "ATGC")
        self.assertEqual(result.score, 100.0)
        self.assertEqual(result.start_position, 2)
        self.assertEqual(result.mismatches, 0)

    def test_best_partial_match(self):
        result = match_guide_to_target("ATGC", "AAAAATGT")
        self.assertEqual(result.aligned_target, "ATGT")
        self.assertEqual(result.score, 75.0)
        self.assertEqual(result.start_position, 4)
        self.assertEqual(result.mismatches, 1)

    def test_no_matching_bases(self):
        result = match_guide_to_target("AAAA", "TTTT")
        self.assertEqual(result.aligned_guide, "AAAA")
        self.assertEqual(result.aligned_target, "TTTT")
        self.assertEqual(result.score, 0.0)
        self.assertEqual(result.start_position, 0)
        self.assertEqual(result.mismatches, 4)

    def test_short_sequence_exact_match(self):
        result = match_guide_to_target("A", "TAC")
        self.assertEqual(result.aligned_guide, "A")
        self.assertEqual(result.aligned_target, "A")
        self.assertEqual(result.score, 100.0)
        self.assertEqual(result.start_position, 1)
        self.assertEqual(result.mismatches, 0)

    def test_short_sequence_mismatch(self):
        result = match_guide_to_target("A", "T")
        self.assertEqual(result.aligned_guide, "A")
        self.assertEqual(result.aligned_target, "T")
        self.assertEqual(result.score, 0.0)
        self.assertEqual(result.start_position, 0)
        self.assertEqual(result.mismatches, 1)

    def test_lowercase_sequences_are_normalized(self):
        result = match_guide_to_target("atgc", "ttatgcaa")
        self.assertEqual(result.guide_sequence, "ATGC")
        self.assertEqual(result.score, 100.0)

    def test_first_best_match_is_selected(self):
        result = match_guide_to_target("ATGC", "ATGTATGA")
        self.assertEqual(result.start_position, 0)

    def test_guide_longer_than_target(self):
        with self.assertRaisesRegex(ValueError, "longer than target"):
            match_guide_to_target("ATGCG", "ATGC")

    def test_invalid_base_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Invalid DNA symbol"):
            match_guide_to_target("ATGX", "ATGC")

    def test_empty_guide_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "cannot be empty"):
            match_guide_to_target("", "ATGC")

    def test_alignment_positions_and_summary(self):
        result = match_guide_to_target("ATGC", "TTATGCAA")
        self.assertEqual(result.start_position, 2)
        self.assertEqual(result.end_position, 5)
        self.assertEqual(result.matches, 4)
        self.assertEqual(result.mismatches, 0)
        self.assertEqual(result.alignment_length, 4)
        self.assertIn("4 matches", result.summary)

    def test_alignment_summary_with_mismatches(self):
        result = match_guide_to_target("ATGC", "AAAAATGT")
        self.assertEqual(result.start_position, 4)
        self.assertEqual(result.end_position, 7)
        self.assertEqual(result.matches, 3)
        self.assertEqual(result.mismatches, 1)
        self.assertEqual(result.alignment_length, 4)
        self.assertIn("1 mismatches", result.summary)



    def test_bit_parallel_results_match_naive_reference(self):
        rng = random.Random(42)
        bases = "ATGC"

        for _ in range(100):
            guide_length = rng.randint(1, 10)
            target_length = rng.randint(guide_length, 25)
            guide = "".join(rng.choice(bases) for _ in range(guide_length))
            target = "".join(rng.choice(bases) for _ in range(target_length))

            expected = []
            for position in range(target_length - guide_length + 1):
                window = target[position:position + guide_length]
                expected.append(sum(a == b for a, b in zip(guide, window)))

            best_position = expected.index(max(expected))
            best_matches = expected[best_position]
            result = match_guide_to_target(guide, target)

            with self.subTest(guide=guide, target=target):
                self.assertEqual(result.start_position, best_position)
                self.assertEqual(result.matches, best_matches)
                self.assertEqual(result.mismatches, guide_length - best_matches)
                self.assertEqual(result.score, best_matches / guide_length * 100)

    def test_custom_scoring_matches_naive_reference(self):
        guide = "ATGC"
        target = "AAAATTTT"
        match_score = 2.5
        mismatch_score = -1.5

        expected_scores = []
        for position in range(len(target) - len(guide) + 1):
            window = target[position:position + len(guide)]
            matches = sum(a == b for a, b in zip(guide, window))
            mismatches = len(guide) - matches
            expected_scores.append(
                matches * match_score + mismatches * mismatch_score
            )

        best_position = expected_scores.index(max(expected_scores))
        result = match_guide_to_target(
            guide,
            target,
            match_score=match_score,
            mismatch_score=mismatch_score,
        )

        self.assertEqual(result.start_position, best_position)
        self.assertEqual(
            result.alignment_score,
            expected_scores[best_position],
        )

    def test_equal_weighted_scores_keep_first_position(self):
        result = match_guide_to_target("AA", "ATTA")
        self.assertEqual(result.start_position, 0)


    def test_result_includes_target_identifier_and_scoring_explanation(self):
        result = match_guide_to_target(
            "ATGC",
            "TTATGCAA",
            match_score=2.0,
            mismatch_score=-1.0,
            target_id="target_42",
        )

        self.assertEqual(result.target_id, "target_42")
        self.assertEqual(result.start_position, 2)
        self.assertEqual(result.end_position, 5)
        self.assertEqual(result.alignment_score, 8.0)
        self.assertIn("4 matches", result.scoring_explanation)
        self.assertIn("0 mismatches", result.scoring_explanation)
        self.assertIn("8.0", result.scoring_explanation)
        self.assertIn("100.00%", result.scoring_explanation)

    def test_metadata_defaults_preserve_existing_callers(self):
        result = match_guide_to_target("ATGC", "TTATGCAA")

        self.assertIsNone(result.target_id)
        self.assertIsNotNone(result.scoring_explanation)
        self.assertEqual(result.score, 100.0)

    def test_scoring_explanation_reports_mismatch_weights(self):
        result = match_guide_to_target(
            "ATGC",
            "AAAAATGT",
            match_score=2.0,
            mismatch_score=-0.5,
            target_id="partial_target",
        )

        self.assertEqual(result.target_id, "partial_target")
        self.assertEqual(result.matches, 3)
        self.assertEqual(result.mismatches, 1)
        self.assertEqual(result.alignment_score, 5.5)
        self.assertIn("3 matches", result.scoring_explanation)
        self.assertIn("1 mismatches", result.scoring_explanation)
        self.assertIn("5.5", result.scoring_explanation)


if __name__ == "__main__":
    unittest.main()
