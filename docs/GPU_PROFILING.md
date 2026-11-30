# GPU Sequence Comparison Profiling

## Purpose

This profiling tool measures OpenCL setup, host-to-device transfer,
kernel computation, device-to-host transfer, and total execution time.

When OpenCL is unavailable, it reports CPU fallback time separately.
GPU timings are left empty and must not be interpreted as measured values.

## Hardware and environment

- Operating system: Windows 11
- Python: 3.14.4
- Graphics: Intel Iris Xe Graphics
- NVIDIA GPU: Not detected
- OpenCL Python package: Not installed (`No module named pyopencl`)

## Configuration

- Guide length: 20 bases
- Target sizes: 1,000; 10,000; 50,000; 100,000 bases
- Correctness: CPU reference comparison

## Results

| Target bases | CPU fallback (ms) | Total time (ms) |
|---:|---:|---:|
| 1,000 | 1.1208 | 61.1367 |
| 10,000 | 11.5215 | 11.7464 |
| 50,000 | 57.6491 | 57.8457 |
| 100,000 | 120.8173 | 121.0567 |

## Bottleneck analysis

OpenCL was unavailable, so no GPU transfer or kernel compute bottleneck
could be measured on this machine.

The measured CPU fallback time increases with target size. For the
100,000-base input, CPU comparison took approximately 120.82 ms.

The first run had a larger total time than its CPU comparison time.
This may include Python import and initialization overhead. It should
not be treated as CPU compute time.

To identify actual GPU bottlenecks, repeat profiling on a machine with
a working OpenCL device. Compare host-to-device transfer, kernel
computation, and device-to-host transfer timings separately.

## Output

Run:

    python benchmarks/profile_gpu.py

Detailed measurements are written to `benchmarks/profiling_results.csv`.
