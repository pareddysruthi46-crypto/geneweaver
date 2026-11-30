# CPU and GPU Prototype Benchmark

## Hardware and environment

- Operating system: Windows-11-10.0.26300-SP0
- Python: 3.14.4
- Processor: Intel64 Family 6 Model 186 Stepping 3, GenuineIntel
- Graphics device: Intel Iris Xe Graphics (detected in PowerShell)
- NVIDIA GPU: Not detected in the collected hardware information

## Benchmark configuration

- Guide length: 20 bases
- Target input sizes: 1000, 10000, 50000, 100000 bases
- Repetitions per measurement: 3
- Timing statistic: median
- Correctness: prototype result checked against CPU reference

## Results

| Target bases | CPU reference (ms) | Prototype (ms) | Execution device | Verified |
|---:|---:|---:|---|---|
| 1000 | 3.232 | 4.454 | CPU | None |
| 10000 | 25.078 | 22.680 | CPU | None |
| 50000 | 118.342 | 123.757 | CPU | None |
| 100000 | 275.496 | 257.513 | CPU | None |

## Notes

- Prototype timings use the public comparison function.
- When OpenCL is available, timings include device/context/program setup.
- If OpenCL is unavailable, the prototype uses CPU fallback; those timings must not be interpreted as GPU performance.
- See `benchmarks/results.csv` for detailed results and fallback reasons.
