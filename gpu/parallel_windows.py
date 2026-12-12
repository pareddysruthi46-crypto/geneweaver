"""Sequence-window comparison with optional OpenCL GPU acceleration."""

from alignment.validation import validate_dna_sequence


DEFAULT_BATCH_SIZE = 65536

_OPENCL_KERNEL = """
__kernel void compare_windows(
    __global const char *guide,
    __global const char *target,
    __global int *scores,
    const int guide_length,
    const int target_offset
)
{
    int position = get_global_id(0);
    int target_position = target_offset + position;
    int matches = 0;

    for (int i = 0; i < guide_length; i++) {
        if (guide[i] == target[target_position + i]) {
            matches++;
        }
    }

    scores[position] = matches;
}
"""


class OpenCLVerificationError(RuntimeError):
    """Raised when OpenCL output differs from the CPU reference."""


def _validate_batch_size(batch_size):
    if isinstance(batch_size, bool) or not isinstance(batch_size, int):
        raise ValueError("Batch size must be a positive integer.")
    if batch_size <= 0:
        raise ValueError("Batch size must be a positive integer.")


def cpu_reference_scores(guide_sequence, target_sequence):
    """Return CPU scores for every fixed-length target window."""
    guide = validate_dna_sequence(guide_sequence)
    target = validate_dna_sequence(target_sequence)

    if len(guide) > len(target):
        raise ValueError(
            "Guide sequence cannot be longer than target sequence."
        )

    guide_length = len(guide)
    return [
        sum(a == b for a, b in zip(
            guide, target[position:position + guide_length]
        ))
        for position in range(len(target) - guide_length + 1)
    ]


def _cpu_scores(guide, target):
    """Backward-compatible wrapper for CPU reference scoring."""
    return cpu_reference_scores(guide, target)


def _opencl_device_metadata(device):
    """Return explicit, JSON-serializable OpenCL device identity details."""
    platform = getattr(device, "platform", None)

    def field(obj, name):
        value = getattr(obj, name, None)
        return value.strip() if isinstance(value, str) else value

    return {
        "platform_name": field(platform, "name"),
        "platform_vendor": field(platform, "vendor"),
        "device_name": field(device, "name"),
        "device_vendor": field(device, "vendor"),
        "device_version": field(device, "version"),
        "driver_version": field(device, "driver_version"),
        "device_type": "GPU",
        "selection_policy": (
            "lexicographically first GPU by platform name/vendor, "
            "device name/vendor/version, and driver version"
        ),
    }


def _select_opencl_gpu(cl):
    """Select a GPU deterministically by reported identity fields.

    OpenCL enumeration order is implementation-dependent, so devices are
    sorted by stable descriptive fields before selecting the first. If
    multiple devices report identical fields, their physical identity
    cannot be distinguished portably by this policy.
    """
    gpu_devices = []

    for platform in cl.get_platforms():
        try:
            devices = platform.get_devices(
                device_type=cl.device_type.GPU
            )
            gpu_devices.extend(devices)
        except Exception:
            continue

    if not gpu_devices:
        raise RuntimeError("No OpenCL GPU devices found.")

    def sort_key(device):
        metadata = _opencl_device_metadata(device)
        keys = (
            "platform_name",
            "platform_vendor",
            "device_name",
            "device_vendor",
            "device_version",
            "driver_version",
        )
        return tuple(
            (metadata[key] or "").casefold()
            for key in keys
        )

    return sorted(gpu_devices, key=sort_key)[0]


def _opencl_scores(guide, target, batch_size=DEFAULT_BATCH_SIZE):
    """Calculate window scores using bounded GPU batches.

    Guide and target data are transferred once. The score buffer is reused
    for each batch to limit device memory usage.
    """
    _validate_batch_size(batch_size)

    import numpy as np
    import pyopencl as cl

    device = _select_opencl_gpu(cl)
    context = cl.Context([device])
    queue = cl.CommandQueue(context)
    program = cl.Program(context, _OPENCL_KERNEL).build()

    guide_bytes = np.frombuffer(guide.encode("ascii"), dtype=np.int8)
    target_bytes = np.frombuffer(target.encode("ascii"), dtype=np.int8)

    window_count = len(target) - len(guide) + 1
    scores = np.empty(window_count, dtype=np.int32)
    buffer_batch_size = min(batch_size, window_count)

    flags = cl.mem_flags
    guide_buffer = cl.Buffer(
        context, flags.READ_ONLY | flags.COPY_HOST_PTR,
        hostbuf=guide_bytes
    )
    target_buffer = cl.Buffer(
        context, flags.READ_ONLY | flags.COPY_HOST_PTR,
        hostbuf=target_bytes
    )
    score_buffer = cl.Buffer(
        context, flags.WRITE_ONLY,
        buffer_batch_size * np.dtype(np.int32).itemsize
    )

    for batch_start in range(0, window_count, batch_size):
        batch_count = min(batch_size, window_count - batch_start)

        program.compare_windows(
            queue,
            (batch_count,),
            None,
            guide_buffer,
            target_buffer,
            score_buffer,
            np.int32(len(guide)),
            np.int32(batch_start),
        )

        batch_scores = np.empty(batch_count, dtype=np.int32)
        cl.enqueue_copy(
            queue, batch_scores, score_buffer
        ).wait()
        scores[batch_start:batch_start + batch_count] = batch_scores

    return scores.tolist(), device.name.strip()


def compare_sequence_windows(
    guide_sequence,
    target_sequence,
    verify_reference=False,
    batch_size=DEFAULT_BATCH_SIZE,
):
    """Compare target windows using OpenCL GPU when available.

    GPU work is split into bounded batches. CPU execution is used whenever
    OpenCL is unavailable or fails. Set verify_reference=True to compare
    GPU scores with CPU scores.
    """
    _validate_batch_size(batch_size)

    guide = validate_dna_sequence(guide_sequence)
    target = validate_dna_sequence(target_sequence)

    if len(guide) > len(target):
        raise ValueError(
            "Guide sequence cannot be longer than target sequence."
        )

    fallback_reason = None
    reference_verified = None

    try:
        scores, device_name = _opencl_scores(
            guide, target, batch_size=batch_size
        )

        if verify_reference:
            reference_scores = cpu_reference_scores(guide, target)
            if scores != reference_scores:
                raise OpenCLVerificationError(
                    "OpenCL scores do not match CPU reference scores: "
                    f"OpenCL={scores}, CPU={reference_scores}"
                )
            reference_verified = True

        execution_device = f"OpenCL GPU: {device_name}"

    except OpenCLVerificationError:
        raise

    except Exception as exc:
        scores = cpu_reference_scores(guide, target)
        execution_device = "CPU"
        fallback_reason = f"{type(exc).__name__}: {exc}"

    best_position = scores.index(max(scores))
    best_matches = scores[best_position]
    alignment_length = len(guide)
    mismatches = alignment_length - best_matches

    return {
        "guide_sequence": guide,
        "target_sequence": target,
        "start_position": best_position,
        "end_position": best_position + alignment_length - 1,
        "matches": best_matches,
        "mismatches": mismatches,
        "alignment_length": alignment_length,
        "score": (best_matches / alignment_length) * 100,
        "execution_device": execution_device,
        "fallback_reason": fallback_reason,
        "reference_verified": reference_verified,
    }
