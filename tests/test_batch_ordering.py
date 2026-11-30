import unittest

from backend.batch import analyze_batch


class TestBatchOrderingAndRepeatability(unittest.TestCase):

    def setUp(self):
        self.records = [
            {
                "record_id": "record-C",
                "guide_sequence": "ATGC",
                "target_sequence": "ATGC",
            },
            {
                "record_id": "record-A",
                "guide_sequence": "AAAA",
                "target_sequence": "AAAT",
            },
            {
                "record_id": "record-B",
                "guide_sequence": "ATGC",
                "target_sequence": "ATGX",
            },
        ]

    def test_batch_preserves_input_order(self):
        response = analyze_batch(self.records)

        self.assertEqual(
            [item["record_id"] for item in response["results"]],
            ["record-C", "record-A", "record-B"],
        )

    def test_partial_invalid_inputs_do_not_stop_batch(self):
        response = analyze_batch(self.records)

        self.assertEqual(response["total"], 3)
        self.assertEqual(response["completed"], 3)
        self.assertEqual(response["succeeded"], 2)
        self.assertEqual(response["failed"], 1)

        self.assertTrue(response["results"][0]["success"])
        self.assertTrue(response["results"][1]["success"])
        self.assertFalse(response["results"][2]["success"])

    def test_invalid_records_have_clear_errors(self):
        response = analyze_batch(self.records)

        errors = response["results"][2]["errors"]

        self.assertTrue(errors)
        self.assertEqual(errors[0]["code"], "INVALID_SEQUENCE")
        self.assertEqual(errors[0]["field"], "target_sequence")

    def test_repeated_runs_return_same_results(self):
        first = analyze_batch(self.records)
        second = analyze_batch(self.records)

        self.assertEqual(first, second)

    def test_progress_order_matches_record_order(self):
        events = []

        analyze_batch(self.records, progress_callback=events.append)

        self.assertEqual(
            [event["record_id"] for event in events],
            ["record-C", "record-A", "record-B"],
        )
        self.assertEqual(
            [event["completed"] for event in events],
            [1, 2, 3],
        )
        self.assertEqual(events[-1]["percent"], 100.0)


if __name__ == "__main__":
    unittest.main()
