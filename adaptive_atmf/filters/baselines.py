"""Non-adaptive comparison filters: arithmetic mean, median, fixed ATMF."""
from __future__ import annotations
import numpy as np
from .common import trim_means_by_count


def arithmetic_mean(sorted_patches: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    n = sorted_patches.shape[1]
    values = np.mean(sorted_patches, axis=1)
    return values, np.zeros(values.shape, dtype=np.float64)


def median_filter(sorted_patches: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    values = np.median(sorted_patches, axis=1)
    return values, np.full(values.shape, 0.5, dtype=np.float64)


def fixed_alpha_trimmed_mean(sorted_patches: np.ndarray,
                             alpha: float = 0.20) -> tuple[np.ndarray, np.ndarray]:
    if not 0 <= alpha < 0.5:
        raise ValueError("alpha must be in [0, 0.5)")
    n = sorted_patches.shape[1]
    k = int(np.floor(alpha * n))
    values = trim_means_by_count(sorted_patches,
                                 np.full(sorted_patches.shape[0], k))
    return values, np.full(values.shape, k / n, dtype=np.float64)
