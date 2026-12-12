import unittest
from types import SimpleNamespace
from unittest.mock import patch

from gpu.parallel_windows import (
    compare_sequence_windows,
    cpu_reference_scores,
    _select_opencl_gpu,
    _opencl_device_metadata,
)


class TestParallelSequenceWindows(unittest.TestCase):

    def test_cpu_reference_scores(self):
        scores = cpu_reference_scores("ATGC", "TTATGCAA")
        self.assertEqual(scores, [1, 0, 4, 0, 0])

    def test_cpu_reference_rejects_longer_guide(self):
        with self.assertRaisesRegex(ValueError, "longer than target"):
            cpu_reference_scores("ATGCG", "ATGC")

    def test_exact_match(self):
        result = compare_sequence_windows("ATGC", "TTATGCAA")
        self.assertEqual(result["start_position"], 2)
        self.assertEqual(result["end_position"], 5)
        self.assertEqual(result["matches"], 4)
        self.assertEqual(result["mismatches"], 0)
        self.assertEqual(result["score"], 100.0)

    def test_best_partial_match(self):
        result = compare_sequence_windows("ATGC", "AAAAATGT")
        self.assertEqual(result["start_position"], 4)
        self.assertEqual(result["matches"], 3)
        self.assertEqual(result["mismatches"], 1)
        self.assertEqual(result["score"], 75.0)

    def test_no_matching_bases(self):
        result = compare_sequence_windows("AAAA", "TTTT")
        self.assertEqual(result["matches"], 0)
        self.assertEqual(result["mismatches"], 4)
        self.assertEqual(result["score"], 0.0)

    def test_lowercase_is_normalized(self):
        result = compare_sequence_windows("atgc", "ttatgcaa")
        self.assertEqual(result["guide_sequence"], "ATGC")
        self.assertEqual(result["score"], 100.0)

    def test_cpu_fallback_or_opencl_execution_is_reported(self):
        result = compare_sequence_windows("ATGC", "TTATGCAA")
        self.assertTrue(
            result["execution_device"].startswith("CPU")
            or result["execution_device"].startswith("OpenCL GPU:")
        )

    @patch("gpu.parallel_windows._opencl_scores")
    def test_opencl_scores_match_cpu_reference(self, mock_opencl):
        mock_opencl.return_value = ([1, 0, 4, 0, 0], "Test Device")

        result = compare_sequence_windows(
            "ATGC", "TTATGCAA", verify_reference=True
        )

        self.assertTrue(result["reference_verified"])
        self.assertEqual(result["execution_device"], "OpenCL GPU: Test Device")

    @patch("gpu.parallel_windows._opencl_scores")
    def test_opencl_reference_mismatch_raises_error(self, mock_opencl):
        mock_opencl.return_value = ([0, 0, 0, 0, 0], "Test Device")

        with self.assertRaisesRegex(
            RuntimeError, "do not match CPU reference scores"
        ):
            compare_sequence_windows(
                "ATGC", "TTATGCAA", verify_reference=True
            )

    def test_guide_longer_than_target(self):
        with self.assertRaisesRegex(ValueError, "longer than target"):
            compare_sequence_windows("ATGCG", "ATGC")

    def test_invalid_base(self):
        with self.assertRaisesRegex(ValueError, "Invalid DNA symbol"):
            compare_sequence_windows("ATGX", "ATGC")


    def test_batch_size_is_passed_to_opencl(self):
        with patch("gpu.parallel_windows._opencl_scores") as mock_opencl:
            mock_opencl.return_value = ([1, 0, 4, 0, 0], "Test Device")

            result = compare_sequence_windows(
                "ATGC", "TTATGCAA",
                verify_reference=True,
                batch_size=2,
            )

        mock_opencl.assert_called_once_with(
            "ATGC", "TTATGCAA", batch_size=2
        )
        self.assertTrue(result["reference_verified"])

    def test_invalid_batch_size_is_rejected(self):
        for batch_size in (0, -1, 1.5, True, "10"):
            with self.subTest(batch_size=batch_size):
                with self.assertRaisesRegex(
                    ValueError, "positive integer"
                ):
                    compare_sequence_windows(
                        "ATGC", "TTATGCAA", batch_size=batch_size
                    )


    @patch("gpu.parallel_windows._opencl_scores")
    def test_batch_sizes_preserve_cpu_reference_results(self, mock_opencl):
        guide = "ATGC"
        target = "TTATGCAA"
        expected_scores = cpu_reference_scores(guide, target)
        mock_opencl.return_value = (expected_scores, "Regression Device")

        for batch_size in (1, 2, 3, 65536):
            with self.subTest(batch_size=batch_size):
                result = compare_sequence_windows(
                    guide,
                    target,
                    verify_reference=True,
                    batch_size=batch_size,
                )

                self.assertEqual(
                    result["start_position"],
                    expected_scores.index(max(expected_scores)),
                )
                self.assertEqual(result["matches"], 4)
                self.assertEqual(result["mismatches"], 0)
                self.assertEqual(result["score"], 100.0)
                self.assertTrue(result["reference_verified"])
                self.assertEqual(
                    result["execution_device"],
                    "OpenCL GPU: Regression Device",
                )

        self.assertEqual(mock_opencl.call_count, 4)

    @patch("gpu.parallel_windows._opencl_scores")
    def test_cpu_fallback_preserves_expected_results(self, mock_opencl):
        mock_opencl.side_effect = RuntimeError("GPU unavailable")

        expected_scores = cpu_reference_scores("ATGC", "TTATGCAA")

        for batch_size in (1, 2, 3, 65536):
            with self.subTest(batch_size=batch_size):
                result = compare_sequence_windows(
                    "ATGC",
                    "TTATGCAA",
                    batch_size=batch_size,
                )

                self.assertEqual(
                    result["start_position"],
                    expected_scores.index(max(expected_scores)),
                )
                self.assertEqual(result["end_position"], 5)
                self.assertEqual(result["matches"], 4)
                self.assertEqual(result["mismatches"], 0)
                self.assertEqual(result["score"], 100.0)
                self.assertEqual(result["execution_device"], "CPU")
                self.assertIn("GPU unavailable", result["fallback_reason"])

    @patch("gpu.parallel_windows._opencl_scores")
    def test_accelerated_results_match_cpu_reference_on_shared_inputs(
        self, mock_opencl
    ):
        test_cases = [
            ("ATGC", "TTATGCAA"),
            ("AAAA", "TTTTAAAA"),
            ("GCTA", "AGCTAGCT"),
            ("CGCG", "AACCGCGT"),
        ]

        for guide, target in test_cases:
            with self.subTest(guide=guide, target=target):
                reference_scores = cpu_reference_scores(guide, target)
                mock_opencl.return_value = (
                    reference_scores,
                    "Comparison Test GPU",
                )

                result = compare_sequence_windows(
                    guide,
                    target,
                    verify_reference=True,
                    batch_size=2,
                )

                self.assertEqual(
                    reference_scores,
                    mock_opencl.return_value[0],
                )
                self.assertTrue(result["reference_verified"])
                self.assertEqual(
                    result["execution_device"],
                    "OpenCL GPU: Comparison Test GPU",
                )
                self.assertEqual(
                    result["matches"],
                    max(reference_scores),
                )
                self.assertEqual(
                    result["start_position"],
                    reference_scores.index(max(reference_scores)),
                )

    @patch("gpu.parallel_windows._opencl_scores")
    def test_cpu_fallback_scores_equal_reference_for_shared_inputs(
        self, mock_opencl
    ):
        mock_opencl.side_effect = RuntimeError("Simulated GPU unavailable")

        test_cases = [
            ("ATGC", "TTATGCAA"),
            ("AAAA", "TTTTAAAA"),
            ("GCTA", "AGCTAGCT"),
            ("CGCG", "AACCGCGT"),
        ]

        for guide, target in test_cases:
            with self.subTest(guide=guide, target=target):
                reference_scores = cpu_reference_scores(guide, target)
                result = compare_sequence_windows(guide, target)

                self.assertEqual(
                    result["execution_device"],
                    "CPU",
                )
                self.assertEqual(
                    result["matches"],
                    max(reference_scores),
                )
                self.assertEqual(
                    result["start_position"],
                    reference_scores.index(max(reference_scores)),
                )
                self.assertEqual(
                    result["score"],
                    max(reference_scores) / len(guide) * 100,
                )


    @patch("gpu.parallel_windows._opencl_scores")
    def test_unsupported_input_type_rejected_before_gpu(self, mock_opencl):
        with self.assertRaises(TypeError):
            compare_sequence_windows(1234, "ATGC")

        mock_opencl.assert_not_called()

    @patch("gpu.parallel_windows._opencl_scores")
    def test_unexpected_gpu_runtime_error_falls_back_safely(self, mock_opencl):
        mock_opencl.side_effect = RuntimeError("Simulated kernel launch failure")

        result = compare_sequence_windows("ATGC", "TTATGCAA")

        self.assertEqual(result["execution_device"], "CPU")
        self.assertEqual(result["start_position"], 2)
        self.assertEqual(result["matches"], 4)
        self.assertEqual(result["score"], 100.0)
        self.assertIn("Simulated kernel launch failure", result["fallback_reason"])


if __name__ == "__main__":
    unittest.main()


class TestOpenCLDeviceSelection(unittest.TestCase):
    def test_selection_is_independent_of_enumeration_order(self):
        platform = SimpleNamespace(name="Platform", vendor="Vendor")

        def make_device(name):
            return SimpleNamespace(
                name=name,
                vendor="GPU Vendor",
                version="OpenCL 3.0",
                driver_version="1.0",
                platform=platform,
            )

        gpu_z = make_device("Z GPU")
        gpu_a = make_device("A GPU")
        platform.get_devices = lambda device_type: [gpu_z, gpu_a]
        fake_cl = SimpleNamespace(
            get_platforms=lambda: [platform],
            device_type=SimpleNamespace(GPU=1),
        )

        self.assertIs(_select_opencl_gpu(fake_cl), gpu_a)

        platform.get_devices = lambda device_type: [gpu_a, gpu_z]
        self.assertIs(_select_opencl_gpu(fake_cl), gpu_a)

    def test_metadata_includes_platform_and_driver(self):
        platform = SimpleNamespace(name="Test Platform", vendor="Platform Vendor")
        device = SimpleNamespace(
            name="Test GPU",
            vendor="Device Vendor",
            version="OpenCL 3.0",
            driver_version="Driver 123",
            platform=platform,
        )

        metadata = _opencl_device_metadata(device)

        self.assertEqual(metadata["platform_name"], "Test Platform")
        self.assertEqual(metadata["platform_vendor"], "Platform Vendor")
        self.assertEqual(metadata["device_name"], "Test GPU")
        self.assertEqual(metadata["device_vendor"], "Device Vendor")
        self.assertEqual(metadata["driver_version"], "Driver 123")
        self.assertEqual(metadata["device_type"], "GPU")
