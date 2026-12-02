"""Proposed symmetry-based adaptive alpha-trimmed mean filter.

Finite-sample procedure from Oten & de Figueiredo (2004), Section IV,
Eqs. (20)-(25). For a candidate alpha, the finite-difference condition
compares m(alpha) with m(alpha - 1/n). The estimator returned is m(alpha)
(the candidate under test), not the next, less-trimmed mean.
"""
from __future__ import annotations
import numpy as np


def proposed_symmetry_filter(sorted_patches: np.ndarray,
                             threshold: float = 0.5) -> tuple[np.ndarray, np.ndarray]:
    """Return filtered values and selected per-window alpha values.

    For n=2N+1 sorted samples, define central means
        A_i = mean(x_(N-i), ..., x_(N+i)), i=0,...,N.
    A_0 is the median. Candidate alpha_i=(N-i)/n covers 1/n,...,N/n
    for i=0,...,N-1. Since m(alpha_i)=A_i and
    m(alpha_i-1/n)=A_(i+1), the paper's finite-difference test is
        D_i = n*|A_i-A_(i+1)| <= T.

    The search starts with the largest alpha (median) and decreases alpha.
    Each passing candidate retains A_i as its output. Search stops at the
    first failing candidate; the last passing candidate is selected. The
    full mean (alpha=0) is used in the final finite difference but is not
    itself a candidate, consistent with the paper's alpha >= 1/n condition.
    If no candidate passes, the median is the conservative fallback.
    """
    if threshold < 0:
        raise ValueError("threshold T must be non-negative")
    x = np.asarray(sorted_patches, dtype=np.float64)
    if x.ndim != 2:
        raise ValueError("sorted_patches must be a 2-D matrix")
    n = x.shape[1]
    if n % 2 != 1:
        raise ValueError("The proposed paper algorithm assumes an odd sample count")
    N = n // 2

    selected = x[:, N].copy()  # fallback and first candidate: median
    selected_alpha = np.full(x.shape[0], N / n, dtype=np.float64)
    active = np.ones(x.shape[0], dtype=bool)

    # Prefix sums make every central-window average O(1) per sample row,
    # rather than repeatedly reducing overlapping slices.
    prefix = np.concatenate(
        (np.zeros((x.shape[0], 1), dtype=np.float64),
         np.cumsum(x, axis=1, dtype=np.float64)), axis=1
    )
    for radius in range(0, N):
        left = N - radius
        right = N + radius + 1
        candidate = (prefix[:, right] - prefix[:, left]) / (2 * radius + 1)

        wider_left = left - 1
        wider_right = right + 1
        next_wider = (prefix[:, wider_right] - prefix[:, wider_left]) / (2 * radius + 3)
        derivative = n * np.abs(candidate - next_wider)

        accepted = active & (derivative <= threshold)
        selected[accepted] = candidate[accepted]
        selected_alpha[accepted] = (N - radius) / n
        active &= derivative <= threshold
        if not np.any(active):
            break

    return selected, selected_alpha
