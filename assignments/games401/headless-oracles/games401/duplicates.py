"""CPU model of the homework's sorted flag/scan/scatter CUDA pipeline."""

from __future__ import annotations

import numpy as np


def _as_vector(values) -> np.ndarray:
    array = np.asarray(values, dtype=np.uint32)
    if array.ndim != 1:
        raise ValueError("duplicate removal expects a one-dimensional array")
    return array


def count_unique_flags(sorted_values) -> np.ndarray:
    """Mark the first element of each run in an already sorted array."""

    values = _as_vector(sorted_values)
    flags = np.zeros(values.size, dtype=np.uint32)
    if values.size:
        flags[0] = 1
        flags[1:] = values[1:] != values[:-1]
    return flags


def exclusive_scan(flags) -> np.ndarray:
    """Return the uint32 exclusive prefix sum used as scatter radix."""

    markers = _as_vector(flags)
    if np.any(markers > 1):
        raise ValueError("unique flags must be zero or one")
    if not markers.size:
        return np.empty(0, dtype=np.uint32)
    inclusive = np.cumsum(markers, dtype=np.uint64)
    if inclusive[-1] > np.iinfo(np.uint32).max:
        raise OverflowError("scan result does not fit the CUDA uint radix")
    return (inclusive - markers).astype(np.uint32)


def scatter_unique(sorted_values, flags, radix) -> np.ndarray:
    """Scatter marked run heads to their exclusive-prefix positions."""

    values = _as_vector(sorted_values)
    markers = _as_vector(flags)
    offsets = _as_vector(radix)
    if values.size != markers.size or values.size != offsets.size:
        raise ValueError("values, flags, and radix must have equal length")
    if np.any(markers > 1):
        raise ValueError("unique flags must be zero or one")
    total = int(markers.sum(dtype=np.uint64))
    output = np.empty(total, dtype=np.uint32)
    selected = markers.astype(bool)
    if total:
        destinations = offsets[selected].astype(np.int64)
        if not np.array_equal(destinations, np.arange(total, dtype=np.int64)):
            raise ValueError("radix is not the exclusive scan of the flags")
        output[destinations] = values[selected]
    return output


def remove_duplicates(values) -> np.ndarray:
    """Sort like Thrust, then execute the homework flag/scan/scatter stages."""

    array = _as_vector(values)
    if not array.size:
        return np.empty(0, dtype=np.uint32)
    ordered = np.sort(array, kind="stable")
    flags = count_unique_flags(ordered)
    radix = exclusive_scan(flags)
    return scatter_unique(ordered, flags, radix)
