import tempfile
import unittest
from pathlib import Path

from backend.workflow import run_fasta_workflow


class TestFastaWorkflow(unittest.TestCase):

    def run_with_files(self, guide, targets):
        with tempfile.TemporaryDirectory() as temp_dir:
            guide_path = Path(temp_dir) / "guide.fasta"
            target_path = Path(temp_dir) / "targets.fasta"

            guide_path.write_text(guide, encoding="utf-8")
            target_path.write_text(targets, encoding="utf-8")

            return run_fasta_workflow(guide_path, target_path)

    def test_multiple_targets_are_ranked(self):
        response = self.run_with_files(
            ">guide_001\nATGC\n",
            ">target_001\nATGA\n>target_002\nATGC\n>target_003\nTTTT\n",
        )

        self.assertTrue(response["success"])
        self.assertEqual(response["total"], 3)
        self.assertEqual(response["succeeded"], 3)
        self.assertEqual(response["failed"], 0)
        self.assertEqual(response["results"][0]["record_id"], "target_002")
        self.assertEqual(response["results"][0]["rank"], 1)

    def test_alignment_error_does_not_stop_other_targets(self):
        response = self.run_with_files(
            ">guide_001\nATGCA\n",
            ">target_short\nATGC\n>target_valid\nATGCA\n",
        )

        self.assertFalse(response["success"])
        self.assertEqual(response["succeeded"], 1)
        self.assertEqual(response["failed"], 1)

        results = {
            item["record_id"]: item
            for item in response["results"]
        }

        self.assertFalse(results["target_short"]["success"])
        self.assertTrue(results["target_valid"]["success"])

    def test_guide_fasta_requires_one_record(self):
        with self.assertRaisesRegex(
            ValueError,
            "exactly one record",
        ):
            self.run_with_files(
                ">guide_001\nATGC\n>guide_002\nAAAA\n",
                ">target_001\nATGC\n",
            )


if __name__ == "__main__":
    unittest.main()
