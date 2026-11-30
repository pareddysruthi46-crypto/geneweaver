"""Run sequence comparison profiling across increasing input sizes."""

import csv
import random
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from gpu.profiling import profile_sequence_comparison

GUIDE = "ACGTACGTACGTACGTACGT"
INPUT_SIZES = [1000, 10000, 50000, 100000]


def main():
    random.seed(42)
    rows = []

    print("Sequence comparison bottleneck profiling")
    print("Guide length:", len(GUIDE))

    for size in INPUT_SIZES:
        target = "".join(random.choices("ACGT", k=size))
        result = profile_sequence_comparison(GUIDE, target)

        row = {"target_length": size, "guide_length": len(GUIDE)}
        row.update(result)
        rows.append(row)

        print(f"\nInput size: {size}")
        for key, value in result.items():
            print(f"  {key}: {value}")

    output = PROJECT_ROOT / "benchmarks" / "profiling_results.csv"

    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print("\nProfiling results saved to:", output)


if __name__ == "__main__":
    main()
