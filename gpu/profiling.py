"""Profile OpenCL sequence comparison transfer and compute bottlenecks."""

import time

from alignment.validation import validate_dna_sequence
from gpu.parallel_windows import _OPENCL_KERNEL, cpu_reference_scores


def _event_time_ms(event):
    """Return OpenCL event duration in milliseconds."""
    return (event.profile.end - event.profile.start) / 1_000_000


def profile_sequence_comparison(guide_sequence, target_sequence):
    """Measure OpenCL setup, transfers, kernel compute and total time.

    If OpenCL is unavailable, report CPU fallback separately.
    GPU transfer and compute timings remain None in fallback mode.
    """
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

        platforms = cl.get_platforms()
        devices = [
            device
            for platform in platforms
            for device in platform.get_devices()
        ]

        if not devices:
            raise RuntimeError("No OpenCL devices found.")

        device = devices[0]
        context = cl.Context([device])
        queue = cl.CommandQueue(
            context,
            properties=cl.command_queue_properties.PROFILING_ENABLE,
        )
        program = cl.Program(context, _OPENCL_KERNEL).build()

        guide_bytes = np.frombuffer(
            guide.encode("ascii"), dtype=np.int8
        ).copy()
        target_bytes = np.frombuffer(
            target.encode("ascii"), dtype=np.int8
        ).copy()

        window_count = len(target) - len(guide) + 1
        scores = np.empty(window_count, dtype=np.int32)

        mf = cl.mem_flags
        guide_buffer = cl.Buffer(
            context, mf.READ_ONLY, guide_bytes.nbytes
        )
        target_buffer = cl.Buffer(
            context, mf.READ_ONLY, target_bytes.nbytes
        )
        score_buffer = cl.Buffer(
            context, mf.WRITE_ONLY, scores.nbytes
        )

        setup_ms = (time.perf_counter() - setup_start) * 1000

        transfer_start = cl.enqueue_copy(
            queue, guide_buffer, guide_bytes
        )
        target_transfer = cl.enqueue_copy(
            queue, target_buffer, target_bytes
        )
        queue.finish()

        host_to_device_ms = (
            _event_time_ms(transfer_start)
            + _event_time_ms(target_transfer)
        )

        kernel_event = program.compare_windows(
            queue,
            (window_count,),
            None,
            guide_buffer,
            target_buffer,
            score_buffer,
            np.int32(len(guide)),
        )
        kernel_event.wait()
        compute_ms = _event_time_ms(kernel_event)

        download_event = cl.enqueue_copy(queue, scores, score_buffer)
        download_event.wait()
        device_to_host_ms = _event_time_ms(download_event)

        reference = cpu_reference_scores(guide, target)
        if scores.tolist() != reference:
            raise RuntimeError("OpenCL results do not match CPU reference.")

        total_ms = (time.perf_counter() - total_start) * 1000

        return {
            "execution_device": f"OpenCL: {device.name}",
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
            "fallback_reason": str(exc),
        }
