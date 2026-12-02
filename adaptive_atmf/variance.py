"""Robust noise-scale estimation used by Taguchi's adaptive filter.

The estimator follows the strategy described in Oten & de Figueiredo (2004),
Eq. (15): compute a scaled MAD in many local windows, take the median of those
local scale estimates, and square it. The factor 1.483 is the Gaussian
consistency factor used by the paper (approximately 1/0.6745).
"""
from __future__ import annotations

import numpy as np


def estimate_noise_variance_mad(channel: np.ndarray, window_size: int = 7,
                                number_of_windows: int = 500,
                                seed: int = 12345) -> float:
    """Estimate a channel's global noise variance by a median of local MADs.

    Assumption: many sampled windows are approximately locally constant, so
    local spread is predominantly due to noise. Textured images and edges can
    bias the estimate upward. MAD has a 50% breakdown point, but it is not a
    universal variance estimator for strongly non-Gaussian noise.
    """
    x = np.asarray(channel, dtype=np.float64)
    if x.ndim != 2:
        raise ValueError("Expected one grayscale/RGB channel as a 2-D array.")
    if window_size < 3 or window_size % 2 == 0:
        raise ValueError("window_size must be odd and >= 3")
    if number_of_windows < 1:
        raise ValueError("number_of_windows must be >= 1")
    h, w = x.shape
    if h < 2 or w < 2:
        raise ValueError("Image dimensions must both be at least 2.")

    radius = window_size // 2
    padded = np.pad(x, ((radius, radius), (radius, radius)), mode="reflect")
    rng = np.random.default_rng(seed)
    rows = rng.integers(0, h, size=number_of_windows)
    cols = rng.integers(0, w, size=number_of_windows)
    offsets = np.arange(window_size)
    # Advanced indexing gathers all sampled local windows at once. The sample
    # selection is identical to the scalar loop but avoids hundreds of Python
    # iterations for each channel. Shape: (number_of_windows, w, w).
    patches = padded[
        rows[:, None, None] + offsets[None, :, None],
        cols[:, None, None] + offsets[None, None, :],
    ]
    medians = np.median(patches, axis=(1, 2))
    deviations = np.abs(patches - medians[:, None, None])
    local_sigmas = 1.483 * np.median(deviations, axis=(1, 2))
    sigma_hat = float(np.median(local_sigmas))
    return sigma_hat ** 2


def estimate_rgb_noise_variance_mad(image: np.ndarray, window_size: int = 7,
                                     number_of_windows: int = 500,
                                     seed: int = 12345) -> np.ndarray:
    """Return three channel-wise MAD variance estimates (R, G, B)."""
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("Expected RGB image with shape (H,W,3).")
    return np.array([
        estimate_noise_variance_mad(image[:, :, c], window_size,
                                    number_of_windows, seed + c)
        for c in range(3)
    ], dtype=np.float64)
