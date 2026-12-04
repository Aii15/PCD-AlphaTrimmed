"""Scientific figures for image comparisons and parameter-performance curves."""
from __future__ import annotations
from pathlib import Path
from typing import Mapping
import math
import matplotlib.pyplot as plt
import numpy as np


def save_image_montage(original: np.ndarray, noisy: np.ndarray,
                       outputs: Mapping[str, np.ndarray], path: str | Path) -> None:
    items = [("Original", original), ("Corrupted", noisy)]
    items.extend((name, image) for name, image in outputs.items())
    columns = min(3, len(items))
    rows = math.ceil(len(items) / columns)
    fig, axes = plt.subplots(rows, columns, figsize=(5 * columns, 4 * rows), squeeze=False)
    for ax, (title, img) in zip(axes.ravel(), items):
        ax.imshow(np.clip(img, 0, 1))
        ax.set_title(title)
        ax.axis("off")
    for ax in axes.ravel()[len(items):]:
        ax.axis("off")
    fig.tight_layout()
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(target, dpi=180, bbox_inches="tight")
    plt.close(fig)


def save_metric_plot(summary, x_column: str, metric: str, path: str | Path,
                     filter_column: str = "filter") -> None:
    """Plot mean metric against one numeric noise parameter or window size."""
    x_labels = {
        "sigma_squared": "Varians derau Gaussian (σ²)",
        "density": "Densitas impuls Salt-and-Pepper (p)",
        "window_size": "Ukuran jendela (piksel)",
    }
    metric_labels = {
        "PSNR_dB": "PSNR (dB)",
        "SNR_dB": "SNR (dB; Pers. 16)",
        "SSIM": "SSIM",
        "MSE": "MSE",
        "MAE": "MAE",
    }
    fig, ax = plt.subplots(figsize=(8, 5))
    for name, group in summary.groupby(filter_column):
        group = group.sort_values(x_column)
        ax.plot(group[x_column], group[f"{metric}_mean"], marker="o", label=name)
    ax.set_xlabel(x_labels.get(x_column, x_column))
    ax.set_ylabel(metric_labels.get(metric, metric))
    ax.set_title(f"Perbandingan {metric_labels.get(metric, metric)}")
    ax.grid(True, alpha=0.25)
    ax.legend()
    fig.tight_layout()
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(target, dpi=180, bbox_inches="tight")
    plt.close(fig)
