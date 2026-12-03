"""RGB orchestration layer for the scalar filter implementations.

The paper's estimators are scalar-valued. This project extends them to RGB
using independent filtering of R, G and B channels. No vector ordering or
cross-channel covariance model is claimed.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
import numpy as np

from .filters.common import iter_window_batches, sorted_windows
from .filters.baselines import arithmetic_mean, median_filter, fixed_alpha_trimmed_mean
from .filters.taguchi import taguchi_filter
from .filters.jaeckel import jaeckel_filter
from .filters.proposed import proposed_symmetry_filter
from .filters.accelerated import (NUMBA_AVAILABLE, filter_channel_numba)

FILTER_NAMES = ("mean", "median", "fixed_atmf", "taguchi", "jaeckel", "proposed")


@dataclass
class FilterOutput:
    image: np.ndarray
    alpha_map: np.ndarray


def filter_channel(channel: np.ndarray, method: str, window_size: int,
                   alpha: float = 0.20, threshold: float = 0.5,
                   noise_variance: Optional[float | np.ndarray] = None,
                   jaeckel_alpha_min: float = 0.15,
                   jaeckel_alpha_max: float = 0.45,
                   batch_rows: int = 32, use_acceleration: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """Apply one filter to one channel, returning filtered channel and alpha map."""
    if method not in FILTER_NAMES:
        raise ValueError(f"Unknown filter {method!r}; choices: {FILTER_NAMES}")
    if method == "fixed_atmf" and not (0.0 <= alpha < 0.5):
        raise ValueError("Fixed ATMF alpha must be in [0, 0.5).")
    if method == "proposed" and threshold < 0.0:
        raise ValueError("Proposed-filter threshold T must be non-negative.")
    x = np.asarray(channel, dtype=np.float32)
    h, w = x.shape
    result = np.empty((h, w), dtype=np.float32)
    alpha_map = np.empty((h, w), dtype=np.float32)

    if method == "taguchi" and noise_variance is None:
        raise ValueError("Taguchi filter requires noise_variance (MAD estimate or oracle map).")

    # The Proposed Filter is the best JIT candidate in our benchmark: its
    # repeated nested central-window reductions benefit from a compiled pixel
    # loop. Taguchi and Jaeckel are already heavily vectorized in NumPy and
    # benchmark faster there. Small images also stay on NumPy to avoid parallel
    # scheduling overhead. The accelerated kernel remains directly testable.
    use_numba = (use_acceleration and NUMBA_AVAILABLE
                 and method == "proposed"
                 and x.size >= 262_144)
    if use_numba:
        return filter_channel_numba(
            x, method, window_size, alpha, threshold, noise_variance,
            jaeckel_alpha_min, jaeckel_alpha_max
        )
    if isinstance(noise_variance, np.ndarray) and noise_variance.shape != (h, w):
        raise ValueError("Noise variance map must match the channel dimensions.")

    variance_iterator = None
    if method == "taguchi" and isinstance(noise_variance, np.ndarray):
        variance_iterator = iter_window_batches(noise_variance, window_size, batch_rows)

    for start, end, patches in iter_window_batches(x, window_size, batch_rows):
        # Avoid work that is not needed by each baseline: Mean needs no sort;
        # Median uses a single kth-element partition; Fixed ATMF and the
        # adaptive estimators retain a full sort because that is faster than
        # multi-kth partitioning for these short 5x5/7x7 windows in benchmarks.
        if method == "mean":
            values = np.mean(patches, axis=1, dtype=np.float64)
            alphas = np.zeros(values.shape, dtype=np.float64)
        elif method == "median":
            n = patches.shape[1]
            mid = n // 2
            if n % 2 == 1:
                values = np.partition(patches, mid, axis=1)[:, mid]
            else:
                partitioned = np.partition(patches, (mid - 1, mid), axis=1)
                values = 0.5 * (partitioned[:, mid - 1] + partitioned[:, mid])
            alphas = np.full(values.shape, 0.5, dtype=np.float64)
        elif method == "fixed_atmf":
            ordered = sorted_windows(patches)
            values, alphas = fixed_alpha_trimmed_mean(ordered, alpha)
        elif method in ("proposed", "jaeckel", "taguchi"):
            ordered = sorted_windows(patches)
            if method == "proposed":
                values, alphas = proposed_symmetry_filter(ordered, threshold)
            elif method == "jaeckel":
                values, alphas = jaeckel_filter(ordered, jaeckel_alpha_min, jaeckel_alpha_max)
            else:  # Taguchi
                if isinstance(noise_variance, np.ndarray):
                    var_start, var_end, var_patches = next(variance_iterator)
                    if (var_start, var_end) != (start, end):
                        raise RuntimeError("Variance-map window alignment error.")
                    local_var = np.mean(var_patches, axis=1)
                else:
                    local_var = float(noise_variance)
                values, alphas = taguchi_filter(ordered, local_var)
        else:  # defensive; all methods are exhaustively dispatched above
            raise RuntimeError("Filter dispatch failed.")

        result[start:end, :] = values.reshape(end - start, w).astype(np.float32)
        alpha_map[start:end, :] = alphas.reshape(end - start, w).astype(np.float32)

    return np.clip(result, 0.0, 1.0), alpha_map


def filter_rgb(image: np.ndarray, method: str, window_size: int = 5,
               alpha: float = 0.20, threshold: float = 0.5,
               noise_variance: Optional[float | np.ndarray] = None,
               jaeckel_alpha_min: float = 0.15,
               jaeckel_alpha_max: float = 0.45,
               batch_rows: int = 32, use_acceleration: bool = True) -> FilterOutput:
    """Filter RGB channels independently using the selected scalar estimator.

    noise_variance can be a scalar (same variance for each local window), a
    three-element vector of per-channel scalar variances, or an HxWx3 oracle
    variance map. For clarity in the experiment runner, per-channel maps are
    passed one channel at a time to filter_channel.
    """
    arr = np.asarray(image, dtype=np.float32)
    if arr.ndim != 3 or arr.shape[2] != 3:
        raise ValueError("filter_rgb expects an RGB image (H,W,3).")
    if not np.all(np.isfinite(arr)):
        raise ValueError("Image has NaN/Inf values.")
    if arr.min() < 0 or arr.max() > 1:
        raise ValueError("Image must be normalized to [0,1].")

    filtered_channels = []
    alpha_channels = []
    for channel_index in range(3):
        channel_variance: Optional[float | np.ndarray]
        if noise_variance is None:
            channel_variance = None
        elif np.isscalar(noise_variance):
            channel_variance = float(noise_variance)
        else:
            var = np.asarray(noise_variance)
            if var.shape == (3,):
                channel_variance = float(var[channel_index])
            elif var.shape == arr.shape:
                channel_variance = var[:, :, channel_index]
            elif var.shape == arr.shape[:2]:
                channel_variance = var
            else:
                raise ValueError("noise_variance must be scalar, length-3, HxW, or HxWx3.")

        filtered, alpha_map = filter_channel(
            arr[:, :, channel_index], method, window_size, alpha, threshold,
            channel_variance, jaeckel_alpha_min, jaeckel_alpha_max, batch_rows, use_acceleration
        )
        filtered_channels.append(filtered)
        alpha_channels.append(alpha_map)

    return FilterOutput(
        image=np.stack(filtered_channels, axis=2),
        alpha_map=np.stack(alpha_channels, axis=2),
    )
