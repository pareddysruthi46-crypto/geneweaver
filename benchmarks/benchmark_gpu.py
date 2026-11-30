"""Benchmark CPU reference and GPU prototype with increasing target sizes."""

import csv
import platform
import random
import statistics
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from gpu.parallel_windows import (
    compare_sequence_windows,
    cpu_reference_scores,
)

GUIDE = "ACGTACGTACGTACGTACGT"
INPUT_SIZES = [1000, 10000, 50000, 100000]
REPEATS = 3


def measure(function):
    """Return median execution time in milliseconds and final result."""
    timings = []
    result = None

    for _ in range(REPEATS):
        start = time.perf_counter()
        result = function()
        timings.append((time.perf_counter() - start) * 1000)

    return statistics.median(timings), result


def main():
    results = []
    random.seed(42)

    print("CPU vs GPU prototype benchmark")
    print("Guide length:", len(GUIDE))
    print("Input sizes:", INPUT_SIZES)
    print("Repeats per test:", REPEATS)
    print()

    for size in INPUT_SIZES:
        target = "".join(
            random.choices("ACGT", k=size)
        )

        cpu_ms, cpu_scores = measure(
            lambda: cpu_reference_scores(GUIDE, target)
        )

        prototype_ms, prototype_result = measure(
            lambda: compare_sequence_windows(
                GUIDE,
                target,
                verify_reference=True,
            )
        )

        expected_matches = max(cpu_scores)
        expected_position = cpu_scores.index(expected_matches)

        if (
            prototype_result["matches"] != expected_matches
            or prototype_result["start_position"] != expected_position
        ):
            raise RuntimeError(
                f"CPU/prototype result mismatch for input size {size}"
            )

        row = {
            "target_length": size,
            "guide_length": len(GUIDE),
            "cpu_reference_ms": round(cpu_ms, 3),
            "prototype_ms": round(prototype_ms, 3),
            "execution_device": prototype_result["execution_device"],
            "reference_verified": prototype_result["reference_verified"],
            "fallback_reason": prototype_result["fallback_reason"] or "",
        }
        results.append(row)

        print(
            f"Input: {size:>6} | "
            f"CPU: {cpu_ms:>10.3f} ms | "
            f"Prototype: {prototype_ms:>10.3f} ms | "
            f"{prototype_result['execution_device']}"
        )

    benchmark_dir = PROJECT_ROOT / "benchmarks"
    docs_dir = PROJECT_ROOT / "docs"
    benchmark_dir.mkdir(exist_ok=True)
    docs_dir.mkdir(exist_ok=True)

    csv_path = benchmark_dir / "results.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    report_path = docs_dir / "GPU_BENCHMARK.md"

    report = [
        "# CPU and GPU Prototype Benchmark",
        "",
        "## Hardware and environment",
        "",
        f"- Operating system: {platform.platform()}",
        f"- Python: {platform.python_version()}",
        f"- Processor: {platform.processor() or 'Not reported'}",
        "- Graphics device: Intel Iris Xe Graphics (detected in PowerShell)",
        "- NVIDIA GPU: Not detected in the collected hardware information",
        "",
        "## Benchmark configuration",
        "",
        f"- Guide length: {len(GUIDE)} bases",
        f"- Target input sizes: {', '.join(map(str, INPUT_SIZES))} bases",
        f"- Repetitions per measurement: {REPEATS}",
        "- Timing statistic: median",
        "- Correctness: prototype result checked against CPU reference",
        "",
        "## Results",
        "",
        "| Target bases | CPU reference (ms) | Prototype (ms) | Execution device | Verified |",
        "|---:|---:|---:|---|---|",
    ]

    for row in results:
        report.append(
            f"| {row['target_length']} "
            f"| {row['cpu_reference_ms']:.3f} "
            f"| {row['prototype_ms']:.3f} "
            f"| {row['execution_device']} "
            f"| {row['reference_verified']} |"
        )

    report.extend([
        "",
        "## Notes",
        "",
        "- Prototype timings use the public comparison function.",
        "- When OpenCL is available, timings include device/context/program setup.",
        "- If OpenCL is unavailable, the prototype uses CPU fallback; those timings "
        "must not be interpreted as GPU performance.",
        "- See `benchmarks/results.csv` for detailed results and fallback reasons.",
        "",
    ])

    report_path.write_text("\n".join(report), encoding="utf-8")

    print()
    print("Benchmark completed.")
    print("CSV results:", csv_path)
    print("Report:", report_path)


if __name__ == "__main__":
    main()
