"""Detect GPU hardware and optional Python acceleration support."""

import importlib.util
import platform
import subprocess


def check_nvidia_gpu():
    """Return NVIDIA utility output or a clear unavailable message."""
    try:
        result = subprocess.run(
            ["nvidia-smi"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if result.returncode == 0:
            return result.stdout.strip() or "NVIDIA utility returned no details."
        return "NVIDIA GPU not detected or nvidia-smi failed."
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
        return f"nvidia-smi is unavailable: {exc}"


def check_windows_gpu():
    """Return GPU names reported by Windows, when running on Windows."""
    if platform.system() != "Windows":
        return ["Windows GPU detection is unavailable on this OS."]

    command = (
        "Get-CimInstance Win32_VideoController | "
        "Select-Object -ExpandProperty Name"
    )

    try:
        result = subprocess.run(
            [
                r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                command,
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )

        if result.returncode == 0 and result.stdout.strip():
            return [
                line.strip()
                for line in result.stdout.splitlines()
                if line.strip()
            ]

        return ["No GPU information returned by Windows."]
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
        return [f"Could not query Windows GPU information: {exc}"]


def check_python_libraries():
    """Report whether optional acceleration libraries are importable."""
    libraries = ("numba", "torch", "cupy", "pyopencl", "numpy")
    availability = {}

    for library in libraries:
        try:
            availability[library] = (
                importlib.util.find_spec(library) is not None
            )
        except (ImportError, ValueError):
            availability[library] = False

    return availability


def check_opencl_gpu():
    """Return OpenCL GPU device names, or an explanatory unavailable result."""
    try:
        import pyopencl as cl
    except ImportError:
        return [], "PyOpenCL is not installed."

    devices_found = []

    try:
        for opencl_platform in cl.get_platforms():
            try:
                devices = opencl_platform.get_devices(
                    device_type=cl.device_type.GPU
                )
                devices_found.extend(
                    device.name.strip() for device in devices
                )
            except Exception:
                continue
    except Exception as exc:
        return [], f"OpenCL platform detection failed: {exc}"

    if not devices_found:
        return [], "No OpenCL GPU devices found."

    return devices_found, None


def main():
    """Print hardware detection and optional acceleration capabilities."""
    print("=== GeneWeaver GPU Capability Check ===")
    print(f"Operating System: {platform.system()} {platform.release()}")
    print(f"Python Version: {platform.python_version()}")

    print("\nGPU Devices:")
    for device in check_windows_gpu():
        print(f"- {device}")

    print("\nNVIDIA Check:")
    print(check_nvidia_gpu())

    print("\nPython Acceleration Libraries:")
    libraries = check_python_libraries()
    for library, installed in libraries.items():
        status = "Available" if installed else "Not installed"
        print(f"- {library}: {status}")

    print("\nOpenCL GPU Check:")
    opencl_devices, error = check_opencl_gpu()
    if opencl_devices:
        for device in opencl_devices:
            print(f"- {device}")
    else:
        print(f"- {error}")

    print("\nExecution support:")
    if opencl_devices:
        print("An OpenCL GPU is detected; runtime execution still needs testing.")
    elif libraries["cupy"]:
        print("CuPy is installed; compatible CUDA runtime/device needs testing.")
    else:
        print("No configured GPU backend detected. CPU fallback is available.")


if __name__ == "__main__":
    main()
