"""Jaeckel adaptive alpha-trimmed mean (Filter III).

The chosen alpha minimizes the sample Winsorized estimate of the asymptotic
variance, as described in Oten & de Figueiredo (2004), Section II-C, Eq. (11).
The search is discrete: alpha=k/n, with alpha restricted to a configured
interval [alpha_min, alpha_max] below 0.5.
"""
from __future__ import annotations
import math
import numpy as np


def jaeckel_filter(sorted_patches: np.ndarray, alpha_min: float = 0.15,
                   alpha_max: float = 0.45) -> tuple[np.ndarray, np.ndarray]:
    if not (0 <= alpha_min <= alpha_max < 0.5):
        raise ValueError("Require 0 <= alpha_min <= alpha_max < 0.5")
    x = np.asarray(sorted_patches, dtype=np.float64)
    if x.ndim != 2:
        raise ValueError("sorted_patches must be a 2-D matrix")
    m, n = x.shape
    if n % 2 != 1:
        raise ValueError("Use an odd-sized neighborhood")

    first_k = max(0, int(math.ceil(alpha_min * n - 1e-12)))
    last_k = min((n - 1) // 2, int(math.floor(alpha_max * n + 1e-12)))
    if first_k > last_k:
        raise ValueError(
            f"No discrete alpha candidates for n={n} in [{alpha_min}, {alpha_max}]. "
            "Adjust the window size or alpha interval."
        )

    best_score = np.full(m, np.inf, dtype=np.float64)
    best_value = np.zeros(m, dtype=np.float64)
    best_alpha = np.zeros(m, dtype=np.float64)

    for k in range(first_k, last_k + 1):
        alpha = k / n
        retained = x[:, k:n-k]
        estimate = np.mean(retained, axis=1)
        lower = x[:, k]
        upper = x[:, n-k-1]
        # Eq. (11): interior squared deviations plus alpha-weighted boundary
        # terms, all divided by (1-2 alpha)^2.
        interior_term = np.sum((retained - estimate[:, None]) ** 2, axis=1) / n
        lower_term = alpha * (lower - estimate) ** 2
        upper_term = alpha * (upper - estimate) ** 2
        score = (interior_term + lower_term + upper_term) / ((1.0 - 2.0 * alpha) ** 2)

        better = score < best_score
        best_score[better] = score[better]
        best_value[better] = estimate[better]
        best_alpha[better] = alpha

    return best_value, best_alpha
