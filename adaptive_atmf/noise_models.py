"""Synthetic noise models for controlled RGB image-restoration experiments.

All images use float32 RGB values in [0, 1]. Variance maps describe the
conditional, pre-clipping variance of the additive corruption. Clipping is a
nonlinear operation and changes the exact distribution near 0 and 1.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, Literal

import numpy as np

NoiseName = Literal["gaussian", "salt_pepper", "speckle", "poisson", "uniform", "mixed"]


@dataclass(frozen=True)
class NoiseConfig:
    name: NoiseName
    sigma: float = 0.05          # Gaussian / speckle standard deviation
    density: float = 0.05        # total probability of salt OR pepper impulse
    amplitude: float = 0.05      # U(-amplitude, amplitude)
    poisson_peak: float = 30.0   # expected count for intensity 1
    clip: bool = True

    def validate(self) -> None:
        if self.name not in {"gaussian", "salt_pepper", "speckle", "poisson", "uniform", "mixed"}:
            raise ValueError(f"Unsupported noise model: {self.name}")
        if self.sigma < 0:
            raise ValueError("sigma must be >= 0")
        if not 0 <= self.density <= 1:
            raise ValueError("density must be in [0, 1]")
        if self.amplitude < 0:
            raise ValueError("amplitude must be >= 0")
        if self.poisson_peak <= 0:
            raise ValueError("poisson_peak must be > 0")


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


def generate_noise(image: np.ndarray, config: NoiseConfig,
                   rng: np.random.Generator) -> NoiseResult:
    """Corrupt an RGB image and return noise metadata and conditional variance.

    Salt-and-pepper impulses are pixel-level: one spatial mask is shared by
    the RGB triplet and replaces the entire color pixel with black or white.
    Gaussian, speckle and uniform random values are generated independently
    for each color channel.

    The mixed model follows a Gaussian-additive image followed by impulse
    replacement. Its variance map is the conditional variance of that mixture
    before clipping. It is not the exact post-clipping variance.
    """
    config.validate()
    clean = _validate_rgb(image)
    h, w, _ = clean.shape
    zeros = np.zeros_like(clean, dtype=np.float32)
    metadata: Dict[str, Any] = asdict(config)

    if config.name == "gaussian":
        noise = rng.normal(0.0, config.sigma, clean.shape).astype(np.float32)
        corrupted = clean + noise
        variance_map = np.full_like(clean, config.sigma ** 2)
        metadata["model_equation"] = "g = f + n; n ~ N(0, sigma^2)"

    elif config.name == "salt_pepper":
        mask = rng.random((h, w))
        pepper = mask < config.density / 2.0
        salt = (mask >= config.density / 2.0) & (mask < config.density)
        corrupted = clean.copy()
        corrupted[pepper, :] = 0.0
        corrupted[salt, :] = 1.0
        # For additive error e: P(e=-f)=p/2, P(e=1-f)=p/2, P(e=0)=1-p.
        mean_error = config.density * (0.5 - clean)
        second_moment = (config.density / 2.0) * (clean ** 2 + (1.0 - clean) ** 2)
        variance_map = np.maximum(second_moment - mean_error ** 2, 0.0)
        metadata["model_equation"] = "impulse replacement: 0 or 1 with probability p/2 each"
        metadata["density_definition"] = "total fraction p of pixels replaced"

    elif config.name == "speckle":
        multiplicative = rng.normal(0.0, config.sigma, clean.shape).astype(np.float32)
        corrupted = clean + clean * multiplicative
        variance_map = (clean ** 2) * (config.sigma ** 2)
        metadata["model_equation"] = "g = f + f*n; n ~ N(0, sigma^2)"

    elif config.name == "poisson":
        counts = rng.poisson(clean * config.poisson_peak).astype(np.float32)
        corrupted = counts / config.poisson_peak
        variance_map = clean / config.poisson_peak
        metadata["model_equation"] = "g = Poisson(f*P)/P; Var(g|f) = f/P"

    elif config.name == "uniform":
        noise = rng.uniform(-config.amplitude, config.amplitude, clean.shape).astype(np.float32)
        corrupted = clean + noise
        variance_map = np.full_like(clean, config.amplitude ** 2 / 3.0)
        metadata["model_equation"] = "g = f + u; u ~ U(-a, a); Var(u)=a^2/3"

    elif config.name == "mixed":
        gaussian = rng.normal(0.0, config.sigma, clean.shape).astype(np.float32)
        corrupted = clean + gaussian
        mask = rng.random((h, w))
        pepper = mask < config.density / 2.0
        salt = (mask >= config.density / 2.0) & (mask < config.density)
        corrupted[pepper, :] = 0.0
        corrupted[salt, :] = 1.0
        # Mixture variance: non-impulse samples carry Gaussian noise;
        # impulse samples are replaced by 0 or 1. Calculated before clipping.
        p = config.density
        mean_error = p * (0.5 - clean)
        second_moment = ((1.0 - p) * (config.sigma ** 2)
                         + (p / 2.0) * (clean ** 2 + (1.0 - clean) ** 2))
        variance_map = np.maximum(second_moment - mean_error ** 2, 0.0)
        metadata["model_equation"] = "Gaussian component with probability 1-p; salt/pepper replacement with probability p"
        metadata["density_definition"] = "total fraction p of pixels replaced"

    else:  # defensive; validation above should make this unreachable
        raise RuntimeError("Noise model dispatch failed.")

    if config.clip:
        corrupted = np.clip(corrupted, 0.0, 1.0)
        metadata["clipping"] = "values saturated to [0, 1] after corruption"
    else:
        metadata["clipping"] = "disabled; output may be outside [0, 1]"

    return NoiseResult(
        image=corrupted.astype(np.float32),
        variance_map=np.broadcast_to(variance_map, clean.shape).astype(np.float32).copy(),
        metadata=metadata,
    )
