import unittest

from alignment.models import (
    SequenceInput,
    AlignmentResult,
    GuideSequence,
    TargetSequence,
)


class TestSequenceInput(unittest.TestCase):

    def test_sequence_input_stores_guide_and_target(self):
        sequence = SequenceInput(
            guide_sequence="ATGCGTAC",
            target_sequence="TACGCATG"
        )

        self.assertEqual(sequence.guide_sequence, "ATGCGTAC")
        self.assertEqual(sequence.target_sequence, "TACGCATG")


class TestAlignmentResult(unittest.TestCase):

    def test_alignment_result_stores_sequences(self):
        result = AlignmentResult(
            guide_sequence="ATGCGTAC",
            target_sequence="TACGCATG"
        )

        self.assertEqual(result.guide_sequence, "ATGCGTAC")
        self.assertEqual(result.target_sequence, "TACGCATG")

    def test_alignment_fields_default_to_none(self):
        result = AlignmentResult(
            guide_sequence="ATGCGTAC",
            target_sequence="TACGCATG"
        )

        self.assertIsNone(result.aligned_guide)
        self.assertIsNone(result.aligned_target)
        self.assertIsNone(result.score)


class TestGuideSequence(unittest.TestCase):

    def test_normalizes_sequence_to_uppercase(self):
        guide = GuideSequence("atgc")
        self.assertEqual(guide.sequence, "ATGC")

    def test_calculates_length(self):
        guide = GuideSequence("ATGC")
        self.assertEqual(guide.length, 4)

    def test_calculates_gc_content(self):
        guide = GuideSequence("ATGC")
        self.assertAlmostEqual(guide.gc_content, 0.5)

    def test_rejects_empty_sequence(self):
        with self.assertRaises(ValueError):
            GuideSequence("")

    def test_rejects_invalid_sequence(self):
        with self.assertRaises(ValueError):
            GuideSequence("ATGX")


class TestTargetSequence(unittest.TestCase):

    def test_normalizes_sequence_to_uppercase(self):
        target = TargetSequence("atgc")
        self.assertEqual(target.sequence, "ATGC")

    def test_calculates_length(self):
        target = TargetSequence("ATGC")
        self.assertEqual(target.length, 4)

    def test_calculates_gc_content(self):
        target = TargetSequence("ATGC")
        self.assertAlmostEqual(target.gc_content, 0.5)

    def test_rejects_empty_sequence(self):
        with self.assertRaises(ValueError):
            TargetSequence("")

    def test_rejects_invalid_sequence(self):
        with self.assertRaises(ValueError):
            TargetSequence("ATGX")


if __name__ == "__main__":
    unittest.main()
