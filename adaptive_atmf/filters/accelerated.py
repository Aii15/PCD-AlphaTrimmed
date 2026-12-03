"""Optional Numba JIT backend for sliding-window filters.

The optimized kernel preserves the mathematical criteria of the NumPy
reference implementations. It avoids materializing and sorting a large
(H*W, window**2) matrix for the whole image: each pixel's window is gathered,
sorted, and filtered inside a compiled loop.

Numba is optional at import time. If it is unavailable, processing.py uses the
vectorized NumPy implementation.
"""
from __future__ import annotations

import numpy as np

try:
    from numba import njit, prange
    NUMBA_AVAILABLE = True
    NUMBA_IMPORT_ERROR = None
except Exception as exc:  # pragma: no cover - depends on local environment
    NUMBA_AVAILABLE = False
    NUMBA_IMPORT_ERROR = exc


if NUMBA_AVAILABLE:
    @njit(cache=True, inline="always")
    def _reflect_index(index: int, length: int) -> int:
        if length <= 1:
            return 0
        period = 2 * (length - 1)
        value = index % period
        if value >= length:
            value = period - value
        return value


    @njit(cache=True, parallel=True)
    def _filter_kernel(image, variance_map, has_variance_map,
                       variance_scalar, method_code, window_size,
                       alpha, threshold, alpha_min, alpha_max):
        h, w = image.shape
        radius = window_size // 2
        n = window_size * window_size
        output = np.empty((h, w), dtype=np.float32)
        alpha_map = np.empty((h, w), dtype=np.float32)

        for flat_index in prange(h * w):
            # The scratch array must be allocated per parallel iteration;
            # sharing it across prange workers would introduce a data race.
            samples = np.empty(n, dtype=np.float64)
            row = flat_index // w
            col = flat_index - row * w
            idx = 0
            for dy in range(-radius, radius + 1):
                rr = _reflect_index(row + dy, h)
                for dx in range(-radius, radius + 1):
                    cc = _reflect_index(col + dx, w)
                    samples[idx] = float(image[rr, cc])
                    idx += 1
            samples.sort()

            value = 0.0
            selected_alpha = 0.0

            # Arithmetic mean baseline.
            if method_code == 0:
                total = 0.0
                for j in range(n):
                    total += samples[j]
                value = total / n
                selected_alpha = 0.0

            # Median baseline.
            elif method_code == 1:
                mid = n // 2
                if n % 2 == 1:
                    value = samples[mid]
                else:
                    value = 0.5 * (samples[mid - 1] + samples[mid])
                selected_alpha = 0.5

            # Fixed alpha-trimmed mean baseline.
            elif method_code == 2:
                k = int(np.floor(alpha * n))
                k = min(max(k, 0), (n - 1) // 2)
                total = 0.0
                for j in range(k, n - k):
                    total += samples[j]
                value = total / (n - 2 * k)
                selected_alpha = k / n

            # Taguchi Filter II, paper equations (4)-(5).
            elif method_code == 3:
                observed_mean = 0.0
                for j in range(n):
                    observed_mean += samples[j]
                observed_mean /= n
                observed_var = 0.0
                for j in range(n):
                    delta = samples[j] - observed_mean
                    observed_var += delta * delta
                observed_var /= (n - 1)

                local_noise_var = variance_scalar
                if has_variance_map:
                    local_noise_var = 0.0
                    idx = 0
                    for dy in range(-radius, radius + 1):
                        rr = _reflect_index(row + dy, h)
                        for dx in range(-radius, radius + 1):
                            cc = _reflect_index(col + dx, w)
                            local_noise_var += float(variance_map[rr, cc])
                            idx += 1
                    local_noise_var /= n
                if local_noise_var < 0.0:
                    local_noise_var = 0.0
                signal_var = max(observed_var - local_noise_var, 0.0)
                denominator = signal_var + local_noise_var
                activity = signal_var / denominator if denominator > 0.0 else 0.0
                activity = min(max(activity, 0.0), 1.0)
                selected_alpha = ((n - 1) * activity) / (2.0 * n)
                k = int(np.floor(selected_alpha * n))
                k = min(max(k, 0), (n - 1) // 2)
                total = 0.0
                for j in range(k, n - k):
                    total += samples[j]
                value = total / (n - 2 * k)

            # Jaeckel Filter III, empirical Winsorized variance, paper Eq. (11).
            elif method_code == 4:
                first_k = int(np.ceil(alpha_min * n - 1e-12))
                last_k = int(np.floor(alpha_max * n + 1e-12))
                first_k = max(first_k, 0)
                last_k = min(last_k, (n - 1) // 2)
                best_score = np.inf
                best_value = samples[n // 2]
                best_alpha = (n // 2) / n
                for k in range(first_k, last_k + 1):
                    retained_count = n - 2 * k
                    estimate = 0.0
                    for j in range(k, n - k):
                        estimate += samples[j]
                    estimate /= retained_count
                    a = k / n
                    interior = 0.0
                    for j in range(k, n - k):
                        delta = samples[j] - estimate
                        interior += delta * delta
                    interior /= n
                    lower_delta = samples[k] - estimate
                    upper_delta = samples[n - k - 1] - estimate
                    score = (interior + a * lower_delta * lower_delta
                             + a * upper_delta * upper_delta) / ((1.0 - 2.0 * a) ** 2)
                    if score < best_score:
                        best_score = score
                        best_value = estimate
                        best_alpha = a
                value = best_value
                selected_alpha = best_alpha

            # Proposed symmetry-adaptive filter, paper Section IV, Eqs. (20)-(25).
            elif method_code == 5:
                middle = n // 2
                running_sum = samples[middle]
                selected_value = samples[middle]
                selected_alpha = middle / n
                for r in range(0, middle):
                    current_count = 2 * r + 1
                    candidate = running_sum / current_count
                    wider_sum = running_sum + samples[middle - r - 1] + samples[middle + r + 1]
                    wider_count = current_count + 2
                    next_candidate = wider_sum / wider_count
                    derivative = n * abs(candidate - next_candidate)
                    if derivative <= threshold:
                        selected_value = candidate
                        selected_alpha = (middle - r) / n
                        running_sum = wider_sum
                    else:
                        break
                value = selected_value

            output[row, col] = value
            alpha_map[row, col] = selected_alpha

        return output, alpha_map


def filter_channel_numba(channel: np.ndarray, method: str, window_size: int,
                         alpha: float = 0.20, threshold: float = 0.5,
                         noise_variance: float | np.ndarray | None = None,
                         jaeckel_alpha_min: float = 0.15,
                         jaeckel_alpha_max: float = 0.45) -> tuple[np.ndarray, np.ndarray]:
    """Run a single 2-D channel through the compiled filter kernel."""
    if not NUMBA_AVAILABLE:
        raise RuntimeError(f"Numba is unavailable: {NUMBA_IMPORT_ERROR}")
    codes = {"mean": 0, "median": 1, "fixed_atmf": 2,
             "taguchi": 3, "jaeckel": 4, "proposed": 5}
    if method not in codes:
        raise ValueError(f"Unknown filter: {method}")
    x = np.ascontiguousarray(channel, dtype=np.float32)
    h, w = x.shape
    if h < 2 or w < 2:
        raise ValueError("Image dimensions must both be at least 2")
    if window_size < 3 or window_size % 2 == 0:
        raise ValueError("window_size must be odd and >= 3")

    has_map = isinstance(noise_variance, np.ndarray)
    if has_map:
        var_map = np.ascontiguousarray(noise_variance, dtype=np.float32)
        if var_map.shape != (h, w):
            raise ValueError("Noise variance map must match channel dimensions")
        var_scalar = 0.0
    else:
        var_map = np.empty((0, 0), dtype=np.float32)
        var_scalar = 0.0 if noise_variance is None else float(noise_variance)

    output, alpha_map = _filter_kernel(
        x, var_map, has_map, var_scalar, codes[method], int(window_size),
        float(alpha), float(threshold), float(jaeckel_alpha_min),
        float(jaeckel_alpha_max)
    )
    return np.clip(output, 0.0, 1.0), alpha_map


def warmup_acceleration() -> bool:
    """Compile the common kernel on a tiny array to move JIT cost upfront."""
    if not NUMBA_AVAILABLE:
        return False
    tiny = np.linspace(0.1, 0.9, 49, dtype=np.float32).reshape(7, 7)
    _filter_kernel(tiny, np.empty((0, 0), dtype=np.float32), False, 0.01,
                   5, 3, 0.2, 0.5, 0.15, 0.45)
    return True
