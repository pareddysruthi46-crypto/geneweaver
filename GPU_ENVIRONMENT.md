# GPU Hardware and Acceleration Environment

## 1. System Information

- Operating System: Windows 11 (64-bit)
- Python Version: 3.14.4
- Processor Architecture: Intel 64-bit
- GPU: Intel(R) Iris(R) Xe Graphics
- GPU Driver Version: 32.0.101.7088
- Numba Version: 0.66.0

## 2. Available Python Libraries

| Library | Status |
|---|---|
| Numba | Installed (0.66.0) |
| PyTorch | Not installed |
| CuPy | Not installed |

## 3. Acceleration Options

### NVIDIA CUDA
- No NVIDIA GPU was detected.
- The `nvidia-smi` command is unavailable.
- NVIDIA CUDA acceleration is not supported by the currently detected hardware.

### Intel GPU
- Intel Iris Xe Graphics is detected.
- Intel GPU acceleration has not yet been configured or tested.
- Any Intel-specific GPU backend must be evaluated separately before being considered supported.

### Numba CPU Acceleration
- Numba 0.66.0 is installed.
- Numba CPU JIT acceleration is a possible option.
- Actual JIT execution and Python 3.14 compatibility must be tested before relying on it.

## 4. Fallback Plan

The application must support CPU execution without requiring a GPU.

1. Use standard Python CPU execution as the primary fallback.
2. Use Numba CPU JIT only when compatibility and runtime tests pass.
3. If GPU acceleration is unavailable, continue processing on the CPU.
4. Do not require CUDA, PyTorch, or CuPy for basic application functionality.
5. Keep GPU-specific functionality optional.

## 5. Compatibility Notes

- Current environment: Windows 11, Python 3.14.4.
- GPU detected: Intel Iris Xe Graphics.
- NVIDIA CUDA availability: Not detected.
- Intel GPU acceleration: Not verified.
- CPU fallback: Required.

## 6. Conclusion

The current development environment has Intel integrated graphics and Numba installed.
GPU acceleration has not yet been verified. The application should use CPU execution
as its reliable fallback until a compatible GPU backend is configured and tested.

## 7. GPU Detection Script

- Detection script: `gpu/detect_gpu.py`
- Successfully detects Intel Iris Xe Graphics using Windows system information.
- NVIDIA check reports that `nvidia-smi` is unavailable.
- Checks for Numba, PyTorch, CuPy, and PyOpenCL availability.
- Current result: No GPU acceleration library is configured.

## 8. Additional Library Evaluation

- PyOpenCL is not installed.
- PyOpenCL may be evaluated for Intel GPU support if a compatible OpenCL runtime is available.
- See `docs/GPU_LIBRARY_COMPARISON.md` for the library comparison and recommendations.

## 9. GPU Backend Setup Requirements

GPU acceleration is optional. The core application must work without
CUDA, PyTorch, CuPy, or PyOpenCL.

To evaluate Intel GPU acceleration:

- Install PyOpenCL using: pip install numpy pyopencl
- Ensure a compatible Intel OpenCL runtime and driver are installed.
- Run `python -m gpu.detect_gpu` to check available OpenCL GPU devices.
- Installing PyOpenCL alone does not guarantee GPU availability.

## 10. CPU Fallback and Execution Verification

The sequence-window implementation attempts to use an available
OpenCL GPU device. It selects GPU devices rather than OpenCL CPU devices.

If OpenCL is unavailable or GPU execution fails, the implementation
continues using CPU execution.

Execution results include:

- `execution_device`: device used for computation.
- `fallback_reason`: reason for CPU fallback, when applicable.
- `reference_verified`: whether GPU results were checked against
  the CPU reference when verification was requested.

GPU execution must not be reported as active unless it has been
successfully verified.

## 11. Current Environment Status

- Intel Iris Xe hardware detection: Successful.
- NVIDIA CUDA: Not available.
- PyOpenCL: Not installed.
- Configured GPU backend: None detected.
- CPU fallback: Available.
- GPU acceleration: Not verified.
