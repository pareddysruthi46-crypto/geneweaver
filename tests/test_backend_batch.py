import unittest

from backend.batch import analyze_batch


class TestBatchAnalysis(unittest.TestCase):

    def test_analyzes_multiple_records(self):
        records = [
            {"record_id": "one", "guide_sequence": "ATGC", "target_sequence": "ATGC"},
            {"record_id": "two", "guide_sequence": "AAAA", "target_sequence": "AAAT"},
        ]

        response = analyze_batch(records)

        self.assertTrue(response["success"])
        self.assertEqual(response["total"], 2)
        self.assertEqual(response["completed"], 2)
        self.assertEqual(response["succeeded"], 2)
        self.assertEqual(response["failed"], 0)
        self.assertEqual(len(response["results"]), 2)

    def test_reports_invalid_record_and_continues(self):
        records = [
            {"record_id": "valid", "guide_sequence": "ATGC", "target_sequence": "ATGC"},
            {"record_id": "invalid", "guide_sequence": "ATGX", "target_sequence": "ATGC"},
            {"record_id": "valid-two", "guide_sequence": "AAAA", "target_sequence": "AAAA"},
        ]

        response = analyze_batch(records)

        self.assertFalse(response["success"])
        self.assertEqual(response["completed"], 3)
        self.assertEqual(response["succeeded"], 2)
        self.assertEqual(response["failed"], 1)
        self.assertTrue(response["results"][0]["success"])
        self.assertFalse(response["results"][1]["success"])
        self.assertTrue(response["results"][2]["success"])
        self.assertTrue(response["results"][1]["errors"])

    def test_progress_callback_reports_each_record(self):
        events = []
        records = [
            {"record_id": "one", "guide_sequence": "ATGC", "target_sequence": "ATGC"},
            {"record_id": "two", "guide_sequence": "AAAA", "target_sequence": "AAAA"},
        ]

        response = analyze_batch(records, progress_callback=events.append)

        self.assertEqual(len(events), 2)
        self.assertEqual(events[-1]["completed"], 2)
        self.assertEqual(events[-1]["total"], 2)
        self.assertEqual(events[-1]["percent"], 100.0)
        self.assertEqual(response["completed"], 2)

    def test_reports_alignment_error_and_continues(self):
        records = [
            {"record_id": "short", "guide_sequence": "ATGCA", "target_sequence": "ATGC"},
            {"record_id": "valid", "guide_sequence": "ATGC", "target_sequence": "ATGC"},
        ]

        response = analyze_batch(records)

        self.assertEqual(response["failed"], 1)
        self.assertTrue(response["results"][1]["success"])
        self.assertEqual(
            response["results"][0]["errors"][0]["code"],
            "ALIGNMENT_ERROR",
        )

    def test_rejects_empty_batch(self):
        with self.assertRaises(ValueError):
            analyze_batch([])

    def test_rejects_non_list_batch(self):
        with self.assertRaises(ValueError):
            analyze_batch("not a list")

    def test_reports_non_object_record(self):
        response = analyze_batch(["invalid record"])

        self.assertEqual(response["failed"], 1)
        self.assertEqual(
            response["results"][0]["errors"][0]["code"],
            "INVALID_RECORD",
        )


if __name__ == "__main__":
    unittest.main()
