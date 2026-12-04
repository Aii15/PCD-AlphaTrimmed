"""Synthetic noise models for controlled RGB image-restoration experiments.

Supported models are Gaussian, Salt-and-Pepper, and Mixed Gaussian +
Salt-and-Pepper. Images are float32 RGB in [0, 1]. Variance maps describe the
conditional, pre-clipping variance; clipping changes the distribution near
intensity boundaries.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, Literal

import numpy as np

NoiseName = Literal["gaussian", "salt_pepper", "mixed"]


@dataclass(frozen=True)
class NoiseConfig:
    """Configuration for one of the three supported synthetic noise models."""
    name: NoiseName
    sigma_squared: float = 0.0025
    density: float = 0.05
    clip: bool = True

    def validate(self) -> None:
        supported = {"gaussian", "salt_pepper", "mixed"}
        if self.name not in supported:
            raise ValueError(
                f"Unsupported noise model: {self.name}. Supported models: {sorted(supported)}"
            )
        if self.name in ("gaussian", "mixed"):
            if not np.isfinite(self.sigma_squared) or self.sigma_squared < 0:
                raise ValueError("sigma_squared (Gaussian noise variance) must be finite and >= 0")
        if self.name in ("salt_pepper", "mixed"):
            if not np.isfinite(self.density) or not 0 <= self.density <= 1:
                raise ValueError("density must be finite and in [0, 1]")


@dataclass
class NoiseResult:
    image: np.ndarray
    variance_map: np.ndarray
    metadata: Dict[str, Any]


def _validate_rgb(image: np.ndarray) -> np.ndarray:
    arr = np.asarray(image, dtype=np.float32)
    if arr.ndim != 3 or arr.shape[2] != 3:
        raise ValueError("Input must be an RGB image with shape (H, W, 3).")
    if not np.all(np.isfinite(arr)):
        raise ValueError("Input image contains NaN or infinite values.")
    if arr.min() < 0 or arr.max() > 1:
        raise ValueError("Input image must be normalized to [0, 1].")
    return arr


def _apply_impulses(image: np.ndarray, density: float,
                    rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Replace whole RGB pixels using one shared spatial impulse mask."""
    h, w, _ = image.shape
    mask = rng.random((h, w))
    pepper = mask < density / 2.0
    salt = (mask >= density / 2.0) & (mask < density)
    result = image.copy()
    result[pepper, :] = 0.0
    result[salt, :] = 1.0
    return result, pepper, salt


def _impulse_error_variance(clean: np.ndarray, density: float) -> np.ndarray:
    """Conditional variance of additive error for black/white replacement."""
    p = density
    mean_error = p * (0.5 - clean)
    second_moment = (p / 2.0) * (clean ** 2 + (1.0 - clean) ** 2)
    return np.maximum(second_moment - mean_error ** 2, 0.0)


def generate_noise(image: np.ndarray, config: NoiseConfig,
                   rng: np.random.Generator) -> NoiseResult:
    """Corrupt RGB input and return its pre-clipping conditional variance map.

    Gaussian: n ~ N(0, sigma^2), g = f + n. The input is sigma_squared;
    the generator derives sigma = sqrt(sigma_squared) for the RNG scale.
    Salt-and-Pepper: replace a total fraction p of RGB pixels with 0 or 1.
    Mixed: add Gaussian noise first, then replace a fraction p with impulses.

    For Salt-and-Pepper, the variance map is the conditional variance of the
    additive replacement error. For Mixed, it is the variance of the mixture
    of non-impulse Gaussian errors and black/white replacement errors. These
    maps are pre-clipping and are used by Taguchi only in oracle mode.
    """
    config.validate()
    clean = _validate_rgb(image)
    metadata: Dict[str, Any] = asdict(config)
    # Record only parameters that apply to the selected model.
    if config.name == "gaussian":
        metadata.pop("density", None)
    elif config.name == "salt_pepper":
        metadata.pop("sigma_squared", None)

    if config.name == "gaussian":
        sigma = float(np.sqrt(config.sigma_squared))
        noise = rng.normal(loc=0.0, scale=sigma, size=clean.shape).astype(np.float32)
        corrupted = clean + noise
        variance_map = np.full_like(clean, config.sigma_squared)
        metadata["sigma_standard_deviation_derived"] = sigma
        metadata["model_equation"] = "g = f + n; n ~ N(0, sigma^2)"

    elif config.name == "salt_pepper":
        corrupted, _, _ = _apply_impulses(clean, config.density, rng)
        variance_map = _impulse_error_variance(clean, config.density)
        metadata["model_equation"] = "impulse replacement: 0 or 1 with probability p/2 each"
        metadata["density_definition"] = "total fraction p of RGB pixels replaced"

    elif config.name == "mixed":
        sigma = float(np.sqrt(config.sigma_squared))
        gaussian = rng.normal(loc=0.0, scale=sigma, size=clean.shape).astype(np.float32)
        gaussian_corrupted = clean + gaussian
        corrupted, _, _ = _apply_impulses(gaussian_corrupted, config.density, rng)
        p = config.density
        mean_error = p * (0.5 - clean)
        second_moment = ((1.0 - p) * config.sigma_squared
                         + (p / 2.0) * (clean ** 2 + (1.0 - clean) ** 2))
        variance_map = np.maximum(second_moment - mean_error ** 2, 0.0)
        metadata["model_equation"] = (
            "Gaussian component with probability 1-p; "
            "salt/pepper replacement with probability p"
        )
        metadata["density_definition"] = "total fraction p of RGB pixels replaced"
        metadata["sigma_standard_deviation_derived"] = sigma

    else:  # Defensive guard; validation above should make this unreachable.
        raise RuntimeError("Noise model dispatch failed.")

    if config.clip:
        corrupted = np.clip(corrupted, 0.0, 1.0)
        metadata["clipping"] = "values saturated to [0, 1] after corruption"
    else:
        metadata["clipping"] = "disabled; output may be outside [0, 1]"

    return NoiseResult(
        image=corrupted.astype(np.float32),
        variance_map=np.asarray(variance_map, dtype=np.float32),
        metadata=metadata,
    )
