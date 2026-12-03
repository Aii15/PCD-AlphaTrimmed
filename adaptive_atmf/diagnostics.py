"""Actual-image luminance histogram helper used by the experiment runner.

The dynamic analysis figures are implemented in actual_diagnostics.py and are
created from the saved data of the user's current experiment.
"""
from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def save_rgb_luminance_histogram(original_rgb: np.ndarray, noisy_rgb: np.ndarray,
                                 outputs: dict[str, np.ndarray], path: str | Path) -> None:
    """Save a luminance-intensity histogram from actual RGB experiment arrays."""
    def luminance(image: np.ndarray) -> np.ndarray:
        image = np.asarray(image, dtype=np.float64)
        return 0.299 * image[..., 0] + 0.587 * image[..., 1] + 0.114 * image[..., 2]

    items = [("Original", luminance(original_rgb)),
             ("Noisy", luminance(noisy_rgb))]
    items.extend((name, luminance(image)) for name, image in outputs.items())

    fig, ax = plt.subplots(figsize=(9, 5.2))
    for label, values in items:
        ax.hist(values.ravel(), bins=np.linspace(0, 1, 61), histtype="step",
                linewidth=1.8, density=False, label=label)
    ax.set_xlim(0, 1)
    ax.set_xlabel("Luminansi")
    ax.set_ylabel("Frekuensi")
    ax.set_title("Histogram luminansi dari citra RGB aktual")
    ax.grid(True, alpha=0.25)
    ax.legend(ncol=2)
    fig.tight_layout()
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(target, dpi=180, bbox_inches="tight")
    plt.close(fig)
