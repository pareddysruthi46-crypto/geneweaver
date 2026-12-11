# GeneWeaver CPU/GPU Benchmark Results

## Hardware and software environment

| Component | Details |
|---|---|
| OS | Windows 11, build 10.0.26300 |
| CPU | Intel Core i5-1334U, 13th Gen |
| Graphics | Intel Iris Xe integrated graphics |
| GPU driver | 32.0.101.7088 |
| Python | 3.14.4, 64-bit |
| Numba | 0.66.0 |
| PyOpenCL | Not installed |
| PyTorch | Not installed |
| CuPy | Not installed |
| NVIDIA CUDA | Not detected; nvidia-smi unavailable |

## Benchmark A: CPU/prototype comparison

Configuration: 20-base guide, deterministic random DNA targets (seed 42), target sizes listed below, 3 repetitions per measurement, median timings. Prototype output is checked against the CPU reference.

| Target length (bases) | CPU reference (ms) | Prototype (ms) | Execution device |
|---:|---:|---:|---|
| 1,000 | 3.232 | 4.454 | CPU |
| 10,000 | 25.078 | 22.680 | CPU |
| 50,000 | 118.342 | 123.757 | CPU |
| 100,000 | 275.496 | 257.513 | CPU |

These prototype measurements ran on CPU. They are not GPU timings and do not establish GPU acceleration or speedup.

## Benchmark B: recorded profiling run

Configuration recorded in benchmark_results/gpu_benchmark_raw.json: guide length 100 bases, target length 1,800 bases, 1,701 windows, 5 repetitions, batch size 256.

| Metric | Result |
|---|---:|
| CPU reference median | 11.6919 ms |
| CPU fallback median | 11.5714 ms |
| CPU fallback end-to-end median | 11.8491 ms |
| Actual GPU runs | 0 |
| CPU fallback runs | 5 |
| GPU compute median | Not measured |

All five prototype profiling runs used CPU fallback because PyOpenCL was missing. The recorded fallback reason was `No module named pyopencl`. Reference verification was true for all five fallback runs. The first end-to-end run included a substantial initialization cost; timings are reported as recorded and not interpreted as GPU performance.

## Reproducibility

From the repository root, run:

```powershell
python benchmarks\benchmark_gpu.py
```

The script uses a fixed random seed, reports CPU-reference and prototype medians, verifies matching results, and writes benchmarks/results.csv and docs/GPU_BENCHMARK.md.

Raw profiling evidence is retained in benchmark_results/gpu_benchmark_raw.json.

## Interpretation and limitations

- No GPU kernel was executed in the measured environment.
- Intel Iris Xe hardware was detected, but an Intel GPU backend was not configured or verified.
- NVIDIA CUDA was unavailable.
- Prototype timing reflects CPU execution/fallback, not GPU throughput.
- No GPU speedup claim is supported by these measurements.
- Results are from one machine and may vary with system load.
- GPU acceleration should only be reported after a compatible backend is installed, device execution is confirmed, and results are verified against the CPU reference.

## CPU fallback

The application remains usable without a GPU backend. CPU execution is the measured fallback and must be identified as such in benchmark reports.
