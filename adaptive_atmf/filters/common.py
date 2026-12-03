"""Shared sliding-window extraction for scalar-valued channel filters."""
from __future__ import annotations
from typing import Iterator
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def iter_window_batches(channel: np.ndarray, window_size: int,
                        batch_rows: int = 32) -> Iterator[tuple[int, int, np.ndarray]]:
    """Yield (row_start, row_end, patches) for bounded-memory processing.

    patches has shape (batch_rows * width, window_size**2). Reflect padding
    is used at image boundaries. Each channel is processed independently.
    """
    x = np.asarray(channel, dtype=np.float64)
    if x.ndim != 2:
        raise ValueError("Each color channel must be a 2-D array.")
    if window_size < 3 or window_size % 2 == 0:
        raise ValueError("window_size must be odd and >= 3")
    if batch_rows < 1:
        raise ValueError("batch_rows must be >= 1")
    h, w = x.shape
    if h < 2 or w < 2:
        raise ValueError("Image height and width must both be >= 2")
    radius = window_size // 2
    padded = np.pad(x, ((radius, radius), (radius, radius)), mode="reflect")
    for start in range(0, h, batch_rows):
        end = min(start + batch_rows, h)
        region = padded[start:end + 2 * radius, :]
        windows = sliding_window_view(region, (window_size, window_size))
        patches = windows.reshape(-1, window_size * window_size)
        yield start, end, patches


def sorted_windows(patches: np.ndarray) -> np.ndarray:
    return np.sort(patches, axis=1)


def trim_means_by_count(sorted_patches: np.ndarray,
                        trim_counts: np.ndarray) -> np.ndarray:
    """Compute row-wise means after trimming k values at each end."""
    x = np.asarray(sorted_patches, dtype=np.float64)
    k = np.asarray(trim_counts, dtype=np.int64).reshape(-1)
    if x.ndim != 2 or x.shape[0] != k.size:
        raise ValueError("Invalid patch/count dimensions")
    n = x.shape[1]
    k = np.clip(k, 0, (n - 1) // 2)
    prefix = np.concatenate([np.zeros((x.shape[0], 1)), np.cumsum(x, axis=1)], axis=1)
    rows = np.arange(x.shape[0])
    sums = prefix[rows, n - k] - prefix[rows, k]
    counts = n - 2 * k
    return sums / counts
