import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from backend.config import load_config
from backend.cli import main


class TestConfigurationLoading(unittest.TestCase):

    def test_default_configuration(self):
        config = load_config()

        self.assertEqual(config.app_name, "GeneWeaver")
        self.assertEqual(config.default_algorithm, "global")
        self.assertEqual(config.max_sequence_length, 10000)
        self.assertEqual(config.match_score, 1.0)
        self.assertEqual(config.mismatch_score, 0.0)
        self.assertFalse(config.debug)

    def test_loads_custom_json_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps({
                "debug": True,
                "default_algorithm": "local",
                "match_score": 3.0,
                "mismatch_score": -2.0,
                "max_sequence_length": 5000,
            }), encoding="utf-8")

            config = load_config(path)

            self.assertTrue(config.debug)
            self.assertEqual(config.default_algorithm, "local")
            self.assertEqual(config.match_score, 3.0)
            self.assertEqual(config.mismatch_score, -2.0)
            self.assertEqual(config.max_sequence_length, 5000)

    def test_missing_settings_use_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(
                json.dumps({"debug": True}),
                encoding="utf-8",
            )

            config = load_config(path)

            self.assertTrue(config.debug)
            self.assertEqual(config.match_score, 1.0)
            self.assertEqual(config.default_algorithm, "global")

    def test_rejects_unknown_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(
                json.dumps({"unknown_setting": True}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "Unknown configuration"):
                load_config(path)

    def test_rejects_invalid_algorithm(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(
                json.dumps({"default_algorithm": "unsupported"}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "default_algorithm"):
                load_config(path)

    def test_rejects_invalid_sequence_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(
                json.dumps({"max_sequence_length": 0}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "max_sequence_length"):
                load_config(path)

    def test_rejects_invalid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text("{invalid", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "Invalid JSON"):
                load_config(path)

    def test_missing_config_file_raises_clear_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.json"

            with self.assertRaisesRegex(FileNotFoundError, "not found"):
                load_config(path)

    def test_cli_uses_config_scoring_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps({
                "match_score": 2.0,
                "mismatch_score": -1.0,
                "minimum_score": 5.0,
            }), encoding="utf-8")

            output = StringIO()
            with redirect_stdout(output):
                code = main([
                    "--guide", "ATGC",
                    "--target", "ATGA",
                    "--config", str(path),
                ])

            response = json.loads(output.getvalue())
            self.assertEqual(code, 0)
            self.assertTrue(response["success"])
            self.assertEqual(response["result"]["match_score"], 2.0)
            self.assertEqual(response["result"]["mismatch_score"], -1.0)
            self.assertEqual(response["result"]["minimum_score"], 5.0)

    def test_cli_arguments_override_config_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps({
                "match_score": 2.0,
                "mismatch_score": -1.0,
            }), encoding="utf-8")

            output = StringIO()
            with redirect_stdout(output):
                code = main([
                    "--guide", "ATGC",
                    "--target", "ATGA",
                    "--config", str(path),
                    "--match-score", "3",
                    "--mismatch-score", "-2",
                ])

            response = json.loads(output.getvalue())
            self.assertEqual(code, 0)
            self.assertEqual(response["result"]["match_score"], 3.0)
            self.assertEqual(response["result"]["mismatch_score"], -2.0)


if __name__ == "__main__":
    unittest.main()
