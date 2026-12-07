import json
import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from gpu.profiling import (
    benchmark_sequence_comparison,
    profile_sequence_comparison,
)


class TestGPUProfiling(unittest.TestCase):

    def test_cpu_fallback_reports_no_gpu_timings(self):
        with patch.dict(sys.modules, {"pyopencl": None}):
            result = profile_sequence_comparison("ACGT", "ACGTACGT")

        self.assertEqual(result["execution_device"], "CPU fallback")
        self.assertIsNone(result["host_to_device_ms"])
        self.assertIsNone(result["compute_ms"])
        self.assertIsNone(result["device_to_host_ms"])
        self.assertIsNotNone(result["cpu_fallback_ms"])
        self.assertTrue(result["reference_verified"])
        self.assertIn("pyopencl", result["fallback_reason"])

    def test_cpu_fallback_time_is_non_negative(self):
        with patch.dict(sys.modules, {"pyopencl": None}):
            result = profile_sequence_comparison("ATGC", "ATGCATGC")

        self.assertGreaterEqual(result["cpu_fallback_ms"], 0)
        self.assertGreaterEqual(result["total_ms"], 0)

    def test_guide_longer_than_target_is_rejected(self):
        with self.assertRaises(ValueError):
            profile_sequence_comparison("ATGCAT", "ATGC")



    def test_repeatable_benchmark_saves_raw_timings(self):
        with tempfile.TemporaryDirectory() as directory:
            report_path = Path(directory) / "raw" / "benchmark.json"

            with patch(
                "gpu.profiling.profile_sequence_comparison"
            ) as mock_profile:
                mock_profile.return_value = {
                    "execution_device": "CPU fallback",
                    "setup_ms": None,
                    "host_to_device_ms": None,
                    "compute_ms": None,
                    "device_to_host_ms": None,
                    "cpu_fallback_ms": 0.25,
                    "total_ms": 0.30,
                    "reference_verified": True,
                    "fallback_reason": "No OpenCL GPU devices found.",
                }

                report = benchmark_sequence_comparison(
                    "ACGT",
                    "ACGTACGT",
                    repetitions=3,
                    batch_size=2,
                    output_path=report_path,
                )

            self.assertEqual(mock_profile.call_count, 3)
            for call in mock_profile.call_args_list:
                self.assertEqual(call.args, ("ACGT", "ACGTACGT"))
                self.assertEqual(call.kwargs, {"batch_size": 2})

            self.assertEqual(len(report["cpu_runs"]), 3)
            self.assertEqual(len(report["gpu_runs"]), 3)
            self.assertEqual(report["summary"]["actual_gpu_runs"], 0)
            self.assertEqual(report["summary"]["cpu_fallback_runs"], 3)
            self.assertEqual(report["summary"]["gpu_compute_median_ms"], None)

            saved_report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(saved_report["repetitions"], 3)
            self.assertEqual(saved_report["guide_sequence"], "ACGT")
            self.assertEqual(len(saved_report["gpu_runs"]), 3)

    def test_benchmark_rejects_invalid_repetitions(self):
        for repetitions in (0, -1, 1.5, True, "3"):
            with self.subTest(repetitions=repetitions):
                with self.assertRaises(ValueError):
                    benchmark_sequence_comparison(
                        "ACGT",
                        "ACGTACGT",
                        repetitions=repetitions,
                    )


    def test_repeated_runs_have_comparable_valid_measurements(self):
        gpu_result = {
            "execution_device": "OpenCL GPU: Test Device",
            "setup_ms": 0.1,
            "host_to_device_ms": 0.05,
            "compute_ms": 0.2,
            "device_to_host_ms": 0.03,
            "cpu_fallback_ms": None,
            "total_ms": 0.5,
            "reference_verified": True,
            "fallback_reason": None,
        }
        fallback_result = {
            "execution_device": "CPU fallback",
            "setup_ms": None,
            "host_to_device_ms": None,
            "compute_ms": None,
            "device_to_host_ms": None,
            "cpu_fallback_ms": 0.25,
            "total_ms": 0.3,
            "reference_verified": True,
            "fallback_reason": "OpenCL unavailable",
        }

        with tempfile.TemporaryDirectory() as directory:
            report_path = Path(directory) / "repeated.json"

            with patch(
                "gpu.profiling.profile_sequence_comparison",
                side_effect=[gpu_result, fallback_result],
            ) as mock_profile:
                report = benchmark_sequence_comparison(
                    "ACGT",
                    "ACGTACGT",
                    repetitions=2,
                    batch_size=2,
                    output_path=report_path,
                )

            self.assertEqual(mock_profile.call_count, 2)
            self.assertEqual(report["window_count"], 5)
            self.assertEqual(report["repetitions"], 2)

            for run in report["cpu_runs"]:
                self.assertEqual(run["window_count"], 5)
                self.assertTrue(math.isfinite(run["elapsed_ms"]))
                self.assertGreaterEqual(run["elapsed_ms"], 0)

            self.assertEqual(report["summary"]["actual_gpu_runs"], 1)
            self.assertEqual(report["summary"]["cpu_fallback_runs"], 1)
            self.assertEqual(report["summary"]["gpu_compute_median_ms"], 0.2)

            saved = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["cpu_runs"], report["cpu_runs"])
            self.assertEqual(saved["gpu_runs"], report["gpu_runs"])
            self.assertEqual(saved["window_count"], report["window_count"])

    def test_unsupported_input_type_rejected_without_gpu_fallback(self):
        with self.assertRaises(TypeError):
            profile_sequence_comparison(1234, "ACGTACGT")


    def test_runtime_error_fallback_includes_exception_type_and_message(self):
        import types

        fake_cl = types.ModuleType("pyopencl")
        with patch.dict(sys.modules, {"pyopencl": fake_cl}):
            with patch("gpu.profiling._select_opencl_gpu") as mock_device:
                mock_device.side_effect = RuntimeError("simulated device failure")
                result = profile_sequence_comparison("ATGC", "TTATGCAA")

        self.assertEqual(result["execution_device"], "CPU fallback")
        self.assertTrue(result["reference_verified"])
        self.assertIn("RuntimeError", result["fallback_reason"])
        self.assertIn("simulated device failure", result["fallback_reason"])


if __name__ == "__main__":
    unittest.main()
