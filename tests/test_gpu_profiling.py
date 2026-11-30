import sys
import unittest
from unittest.mock import patch

from gpu.profiling import profile_sequence_comparison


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


if __name__ == "__main__":
    unittest.main()
