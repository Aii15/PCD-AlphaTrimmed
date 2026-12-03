"""Taguchi adaptive alpha-trimmed mean (Filter II).

Implements the local activity coefficient in Oten & de Figueiredo (2004),
Eqs. (4)-(5). The filter requires a noise-variance input. A scalar estimate
is used in MAD mode; an oracle spatial variance map may be used in controlled
synthetic experiments, but must be reported as such.
"""
from __future__ import annotations
import numpy as np
from .common import trim_means_by_count


def taguchi_filter(sorted_patches: np.ndarray,
                   local_noise_variance: np.ndarray | float
                   ) -> tuple[np.ndarray, np.ndarray]:
    x = np.asarray(sorted_patches, dtype=np.float64)
    if x.ndim != 2:
        raise ValueError("sorted_patches must be a 2-D matrix")
    n = x.shape[1]
    if np.isscalar(local_noise_variance):
        noise_var = np.full(x.shape[0], float(local_noise_variance), dtype=np.float64)
    else:
        noise_var = np.asarray(local_noise_variance, dtype=np.float64).reshape(-1)
        if noise_var.size != x.shape[0]:
            raise ValueError("local_noise_variance must have one value per patch")
    noise_var = np.maximum(noise_var, 0.0)

    # Sample variance of observed local samples.
    observed_var = np.var(x, axis=1, ddof=1)
    estimated_signal_var = np.maximum(observed_var - noise_var, 0.0)
    denominator = estimated_signal_var + noise_var
    activity = np.divide(estimated_signal_var, denominator,
                         out=np.zeros_like(estimated_signal_var),
                         where=denominator > 0)
    activity = np.clip(activity, 0.0, 1.0)

    # Taguchi alpha: (n-1)k_i/(2n), always below 0.5.
    alpha = ((n - 1) * activity) / (2.0 * n)
    trim_count = np.floor(alpha * n).astype(np.int64)
    values = trim_means_by_count(x, trim_count)
    return values, alpha
