import importlib.util
import math
import statistics
import unittest
from pathlib import Path
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]


def load_script_module(module_name, relative_path):
    script_path = ROOT / relative_path
    spec = importlib.util.spec_from_file_location(module_name, script_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


benchmark_cpu = load_script_module(
    "geneweaver_benchmark_cpu", "benchmarks/benchmark_cpu.py"
)
benchmark_gpu = load_script_module(
    "geneweaver_benchmark_gpu", "benchmarks/benchmark_gpu.py"
)


class TestBenchmarkScripts(unittest.TestCase):

    def test_cpu_benchmark_rejects_invalid_repetitions(self):
        for repetitions in (0, -1, 1.5, True, "3"):
            with self.subTest(repetitions=repetitions):
                with self.assertRaisesRegex(ValueError, "positive integer"):
                    benchmark_cpu.benchmark(repetitions=repetitions)

    def test_cpu_sequence_generation_is_repeatable(self):
        first = benchmark_cpu.make_sequence(128, seed=42)
        second = benchmark_cpu.make_sequence(128, seed=42)

        self.assertEqual(first, second)
        self.assertEqual(len(first), 128)
        self.assertTrue(set(first) <= set("ATGC"))

    def test_gpu_measure_repeats_same_callable_and_returns_median(self):
        measured_function = Mock(return_value=[1, 2, 3])
        clock_values = [0.0, 0.001, 0.002, 0.004, 0.008, 0.012]

        with patch.object(
            benchmark_gpu.time, "perf_counter", side_effect=clock_values
        ):
            elapsed_ms, result = benchmark_gpu.measure(measured_function)

        self.assertEqual(measured_function.call_count, benchmark_gpu.REPEATS)
        self.assertEqual(result, [1, 2, 3])
        self.assertTrue(math.isfinite(elapsed_ms))
        self.assertGreaterEqual(elapsed_ms, 0)
        self.assertAlmostEqual(elapsed_ms, statistics.median([1.0, 2.0, 4.0]))


if __name__ == "__main__":
    unittest.main()
