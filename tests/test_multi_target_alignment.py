import unittest

from alignment.baseline import match_guide_to_targets


class TestMultiTargetAlignment(unittest.TestCase):
    def test_preserves_target_ids(self):
        results = match_guide_to_targets(
            "ATGC",
            ["ATGA", "ATGC"],
            target_ids=["target-A", "target-B"],
        )

        self.assertEqual(
            [result.target_id for result in results],
            ["target-A", "target-B"],
        )

    def test_rejects_target_ids_length_mismatch(self):
        with self.assertRaises(ValueError):
            match_guide_to_targets(
                "ATGC",
                ["ATGA", "ATGC"],
                target_ids=["only-one"],
            )

    def test_rejects_empty_target_id(self):
        with self.assertRaises(ValueError):
            match_guide_to_targets(
                "ATGC",
                ["ATGA"],
                target_ids=[""],
            )

    def test_returns_one_result_per_target(self):
        results = match_guide_to_targets(
            "ATGC",
            ["ATGA", "ATGC", "TTTT"],
        )

        self.assertEqual(len(results), 3)

    def test_preserves_target_order(self):
        targets = ["ATGA", "ATGC", "TTTT"]

        results = match_guide_to_targets("ATGC", targets)

        self.assertEqual(
            [result.target_sequence for result in results],
            targets,
        )

    def test_returns_individual_scores(self):
        results = match_guide_to_targets(
            "ATGC",
            ["ATGA", "ATGC", "TTTT"],
        )

        self.assertEqual(
            [result.score for result in results],
            [75.0, 100.0, 25.0],
        )

    def test_uses_configurable_scoring(self):
        results = match_guide_to_targets(
            "ATGC",
            ["ATGA", "ATGC"],
            match_score=2,
            mismatch_score=-1,
        )

        self.assertEqual(
            [result.alignment_score for result in results],
            [5.0, 8.0],
        )

    def test_rejects_empty_targets(self):
        with self.assertRaises(ValueError):
            match_guide_to_targets("ATGC", [])

    def test_rejects_string_instead_of_target_list(self):
        with self.assertRaises(ValueError):
            match_guide_to_targets("ATGC", "ATGA")


if __name__ == "__main__":
    unittest.main()

