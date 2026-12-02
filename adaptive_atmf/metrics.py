"""Full-reference image quality metrics for normalized RGB images."""
from __future__ import annotations

import numpy as np


def _check_pair(reference: np.ndarray, test: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    a = np.asarray(reference, dtype=np.float64)
    b = np.asarray(test, dtype=np.float64)
    if a.shape != b.shape:
        raise ValueError(f"Image shape mismatch: {a.shape} vs {b.shape}")
    if a.ndim != 3 or a.shape[2] != 3:
        raise ValueError("Metrics expect RGB images with shape (H,W,3).")
    return a, b


def mse(reference: np.ndarray, test: np.ndarray) -> float:
    a, b = _check_pair(reference, test)
    return float(np.mean((a - b) ** 2))


def mae(reference: np.ndarray, test: np.ndarray) -> float:
    a, b = _check_pair(reference, test)
    return float(np.mean(np.abs(a - b)))


def psnr(reference: np.ndarray, test: np.ndarray, data_range: float = 1.0) -> float:
    if data_range <= 0:
        raise ValueError("data_range must be positive")
    error = mse(reference, test)
    if error == 0:
        return float("inf")
    return float(10.0 * np.log10((data_range ** 2) / error))


def ssim(reference: np.ndarray, test: np.ndarray, data_range: float = 1.0) -> float:
    a, b = _check_pair(reference, test)
    try:
        from skimage.metrics import structural_similarity
    except ImportError as exc:
        raise ImportError("SSIM requires scikit-image. Install requirements.txt.") from exc
    smallest = min(a.shape[0], a.shape[1])
    win_size = min(7, smallest if smallest % 2 == 1 else smallest - 1)
    if win_size < 3:
        raise ValueError("SSIM requires image dimensions of at least 3 pixels.")
    return float(structural_similarity(a, b, channel_axis=2,
                                       data_range=data_range, win_size=win_size))


def snr(reference: np.ndarray, test: np.ndarray) -> float:
    """Signal-to-noise ratio in dB following Oten & de Figueiredo (2004), Eq. (16).

    The RGB extension sums signal and squared-error energy across all spatial
    positions and the three color channels. It is not PSNR: PSNR uses the
    peak value of the signal range, while this SNR uses signal energy.
    """
    a, b = _check_pair(reference, test)
    signal_energy = float(np.sum(a * a))
    error_energy = float(np.sum((b - a) ** 2))
    if error_energy == 0.0:
        return float("inf")
    if signal_energy == 0.0:
        return float("-inf")
    return float(10.0 * np.log10(signal_energy / error_energy))


def calculate_metrics(reference: np.ndarray, test: np.ndarray) -> dict[str, float]:
    return {
        "SNR_dB": snr(reference, test),
        "MSE": mse(reference, test),
        "MAE": mae(reference, test),
        "PSNR_dB": psnr(reference, test),
        "SSIM": ssim(reference, test),
    }
