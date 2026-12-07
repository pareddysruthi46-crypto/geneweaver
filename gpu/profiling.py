"""Profile batched OpenCL sequence comparison and data transfers."""

import json
import platform
import statistics
import sys
import time
from pathlib import Path

from alignment.validation import validate_dna_sequence
from gpu.parallel_windows import (
    DEFAULT_BATCH_SIZE,
    _OPENCL_KERNEL,
    _select_opencl_gpu,
    _validate_batch_size,
    cpu_reference_scores,
)


def _event_time_ms(event):
    """Return OpenCL event duration in milliseconds."""
    return (event.profile.end - event.profile.start) / 1_000_000


def profile_sequence_comparison(
    guide_sequence,
    target_sequence,
    batch_size=DEFAULT_BATCH_SIZE,
):
    """Measure setup, one-time uploads, batched compute and downloads.

    If OpenCL is unavailable, report CPU fallback separately.
    """
    _validate_batch_size(batch_size)

    guide = validate_dna_sequence(guide_sequence)
    target = validate_dna_sequence(target_sequence)

    if len(guide) > len(target):
        raise ValueError(
            "Guide sequence cannot be longer than target sequence."
        )

    total_start = time.perf_counter()

    try:
        import numpy as np
        import pyopencl as cl

        setup_start = time.perf_counter()

        device = _select_opencl_gpu(cl)
        context = cl.Context([device])
        queue = cl.CommandQueue(
            context,
            properties=cl.command_queue_properties.PROFILING_ENABLE,
        )
        program = cl.Program(context, _OPENCL_KERNEL).build()

        guide_bytes = np.frombuffer(
            guide.encode("ascii"), dtype=np.int8
        )
        target_bytes = np.frombuffer(
            target.encode("ascii"), dtype=np.int8
        )

        window_count = len(target) - len(guide) + 1
        buffer_batch_size = min(batch_size, window_count)
        scores = np.empty(window_count, dtype=np.int32)

        mf = cl.mem_flags
        guide_buffer = cl.Buffer(
            context, mf.READ_ONLY, guide_bytes.nbytes
        )
        target_buffer = cl.Buffer(
            context, mf.READ_ONLY, target_bytes.nbytes
        )
        score_buffer = cl.Buffer(
            context,
            mf.WRITE_ONLY,
            buffer_batch_size * np.dtype(np.int32).itemsize,
        )

        setup_ms = (time.perf_counter() - setup_start) * 1000

        guide_upload = cl.enqueue_copy(
            queue, guide_buffer, guide_bytes
        )
        target_upload = cl.enqueue_copy(
            queue, target_buffer, target_bytes
        )
        queue.finish()

        host_to_device_ms = (
            _event_time_ms(guide_upload)
            + _event_time_ms(target_upload)
        )

        compute_ms = 0.0
        device_to_host_ms = 0.0

        for batch_start in range(0, window_count, batch_size):
            batch_count = min(batch_size, window_count - batch_start)

            kernel_event = program.compare_windows(
                queue,
                (batch_count,),
                None,
                guide_buffer,
                target_buffer,
                score_buffer,
                np.int32(len(guide)),
                np.int32(batch_start),
            )
            kernel_event.wait()
            compute_ms += _event_time_ms(kernel_event)

            batch_scores = np.empty(batch_count, dtype=np.int32)
            download_event = cl.enqueue_copy(
                queue, batch_scores, score_buffer
            )
            download_event.wait()
            device_to_host_ms += _event_time_ms(download_event)

            scores[batch_start:batch_start + batch_count] = batch_scores

        reference = cpu_reference_scores(guide, target)
        if scores.tolist() != reference:
            raise RuntimeError("OpenCL results do not match CPU reference.")

        total_ms = (time.perf_counter() - total_start) * 1000

        return {
            "execution_device": f"OpenCL GPU: {device.name.strip()}",
            "setup_ms": round(setup_ms, 6),
            "host_to_device_ms": round(host_to_device_ms, 6),
            "compute_ms": round(compute_ms, 6),
            "device_to_host_ms": round(device_to_host_ms, 6),
            "cpu_fallback_ms": None,
            "total_ms": round(total_ms, 6),
            "reference_verified": True,
            "fallback_reason": None,
        }

    except Exception as exc:
        cpu_start = time.perf_counter()
        scores = cpu_reference_scores(guide, target)
        cpu_ms = (time.perf_counter() - cpu_start) * 1000

        total_ms = (time.perf_counter() - total_start) * 1000

        return {
            "execution_device": "CPU fallback",
            "setup_ms": None,
            "host_to_device_ms": None,
            "compute_ms": None,
            "device_to_host_ms": None,
            "cpu_fallback_ms": round(cpu_ms, 6),
            "total_ms": round(total_ms, 6),
            "reference_verified": scores == cpu_reference_scores(
                guide, target
            ),
            "fallback_reason": f"{type(exc).__name__}: {exc}",
        }



def benchmark_sequence_comparison(
    guide_sequence,
    target_sequence,
    repetitions=5,
    batch_size=DEFAULT_BATCH_SIZE,
    output_path="benchmark_results/gpu_benchmark_raw.json",
):
    """Repeat CPU and GPU measurements on identical sequences.

    Raw per-run timings and execution-device information are saved as JSON.
    CPU fallback runs are explicitly identified and are not treated as GPU
    measurements.
    """
    if (
        isinstance(repetitions, bool)
        or not isinstance(repetitions, int)
        or repetitions <= 0
    ):
        raise ValueError("Repetitions must be a positive integer.")

    _validate_batch_size(batch_size)

    guide = validate_dna_sequence(guide_sequence)
    target = validate_dna_sequence(target_sequence)

    if len(guide) > len(target):
        raise ValueError(
            "Guide sequence cannot be longer than target sequence."
        )

    cpu_runs = []
    gpu_runs = []

    for run_number in range(1, repetitions + 1):
        cpu_start = time.perf_counter()
        cpu_scores = cpu_reference_scores(guide, target)
        cpu_elapsed_ms = (time.perf_counter() - cpu_start) * 1000

        cpu_runs.append({
            "run": run_number,
            "execution_device": "CPU",
            "elapsed_ms": round(cpu_elapsed_ms, 6),
            "window_count": len(cpu_scores),
        })

        gpu_result = profile_sequence_comparison(
            guide,
            target,
            batch_size=batch_size,
        )

        gpu_runs.append({
            "run": run_number,
            **gpu_result,
        })

        if gpu_result["reference_verified"] is not True:
            raise RuntimeError("Benchmark result failed CPU reference verification.")

    actual_gpu_runs = [
        run for run in gpu_runs
        if run["execution_device"].startswith("OpenCL GPU:")
    ]

    report = {
        "benchmark": "GeneWeaver CPU-GPU sequence comparison",
        "python_version": sys.version,
        "platform": platform.platform(),
        "guide_sequence": guide,
        "target_sequence": target,
        "guide_length": len(guide),
        "target_length": len(target),
        "window_count": len(target) - len(guide) + 1,
        "repetitions": repetitions,
        "batch_size": batch_size,
        "timing_notes": {
            "cpu_elapsed_ms": "CPU reference scoring wall-clock time.",
            "gpu_total_ms": (
                "GPU profiling end-to-end time, including setup, transfers, "
                "computation and CPU reference verification."
            ),
            "gpu_compute_ms": "OpenCL kernel execution time only.",
            "fallback": "CPU fallback is recorded separately, not as GPU timing.",
        },
        "cpu_runs": cpu_runs,
        "gpu_runs": gpu_runs,
        "summary": {
            "cpu_median_ms": round(
                statistics.median(run["elapsed_ms"] for run in cpu_runs), 6
            ),
            "actual_gpu_runs": len(actual_gpu_runs),
            "cpu_fallback_runs": repetitions - len(actual_gpu_runs),
            "gpu_compute_median_ms": (
                round(
                    statistics.median(
                        run["compute_ms"] for run in actual_gpu_runs
                    ),
                    6,
                )
                if actual_gpu_runs else None
            ),
        },
    }

    report_path = Path(output_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    report["report_file"] = str(report_path)
    return report
