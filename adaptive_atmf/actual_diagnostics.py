"""Figures computed from the *actual current experiment run*.

Unlike the paper-inspired synthetic diagnostic suite, this module never
creates a separate constant field or step-edge experiment. It reads the actual
metrics produced by experiment.py and the actual original/noisy/restored RGB
images saved for each condition.

Figures:
- Metric against the selected noise parameter(s), split by image/window.
- For mixed noise, metric heatmaps over (Gaussian variance sigma squared, impulse density).
- Actual RGB-luminance surfaces and histograms for original/noisy/restored data.
- Actual noise and restoration residual histograms.

The scalar 3-D surface is the Rec.601-style luminance projection of the actual
RGB image. It is a visualization, not an additional filtering operation.
"""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Iterable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .image_io import load_rgb

FILTER_LABELS = {
    "mean": "Arithmetic Mean",
    "median": "Median",
    "fixed_atmf": "Fixed Alpha-Trimmed Mean",
    "taguchi": "Taguchi (Filter II)",
    "jaeckel": "Jaeckel (Filter III)",
    "proposed": "Proposed Adaptive ATMF",
}
PARAMETER_INFO = {
    "gaussian": ("sigma_squared", "Varians derau Gaussian (σ²)"),
    "salt_pepper": ("density", "Densitas impuls Salt-and-Pepper (p)"),
}
METRIC_LABELS = {
    "SNR_dB": "Rasio sinyal terhadap galat (SNR), Persamaan (16) paper (dB)",
    "PSNR_dB": "Rasio puncak sinyal terhadap galat (PSNR) (dB)",
    "SSIM": "Indeks kemiripan struktur (SSIM)",
    "MSE": "Rata-rata kuadrat galat (MSE)",
    "MAE": "Rata-rata galat absolut (MAE)",
    "runtime_seconds": "Waktu proses total (detik)",
}
# Compact labels are used inside plot axes to prevent the title and rotated
# y-axis label from colliding. The full theoretical names remain in the GUI.
METRIC_AXIS_LABELS = {
    "SNR_dB": "SNR (dB; Pers. 16)",
    "PSNR_dB": "PSNR (dB)",
    "SSIM": "SSIM",
    "MSE": "MSE",
    "MAE": "MAE",
    "runtime_seconds": "Waktu proses (detik)",
}
METRIC_FILE_LABELS = {
    "SNR_dB": "snr_persamaan_16_db",
    "PSNR_dB": "psnr_db",
    "SSIM": "kemiripan_struktur_ssim",
    "MSE": "rata_rata_kuadrat_galat_mse",
    "MAE": "rata_rata_galat_absolut_mae",
    "runtime_seconds": "waktu_proses_detik",
}
PARAMETER_FILE_LABELS = {
    "sigma_squared": "varians_derau_gaussian",
    "sigma": "simpangan_baku_derau_data_lama",
    "density": "densitas_impuls",
}


def _gaussian_parameter_info(frame: pd.DataFrame) -> tuple[str | None, str]:
    """Resolve the current variance column or a legacy sigma column.

    New runs always store ``sigma_squared``. Older result CSVs stored the
    standard deviation in ``sigma``; keep those readable without relabeling
    their old values as variances.
    """
    if "sigma_squared" in frame.columns:
        return "sigma_squared", "Varians derau Gaussian (σ²)"
    if "sigma" in frame.columns:
        return "sigma", "Simpangan baku derau Gaussian (σ) — data versi lama"
    return None, "Varians derau Gaussian (σ²)"


def _slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", str(text)).strip("_.") or "item"


def _luminance(rgb: np.ndarray) -> np.ndarray:
    x = np.asarray(rgb, dtype=np.float64)
    return 0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2]


def _downsample_2d(array: np.ndarray, max_side: int = 48) -> np.ndarray:
    """Subsample a 2-D map for responsive 3-D plotting without changing data."""
    z = np.asarray(array, dtype=np.float64)
    step = max(1, int(math.ceil(max(z.shape) / max_side)))
    return z[::step, ::step]


def _metric_direction(metric: str) -> bool:
    """True if lower metric is better (used for descriptive annotations)."""
    return metric in {"MSE", "MAE", "runtime_seconds"}


def generate_metric_figures(metrics_csv: str | Path | pd.DataFrame, output_dir: str | Path,
                            noise_model: str, metric: str = "SNR_dB") -> list[Path]:
    """Generate plots from the raw measurements of the current experiment.

    Each image and each window size gets its own figure so that images or
    neighborhood sizes are not silently pooled into a misleading average.
    Standard deviation bars are computed across repeats/observations in the
    actual run. For mixed noise, a 2-D heatmap is used when both Gaussian variance and
    density vary; otherwise the varying parameter is shown as a line chart.
    """
    if isinstance(metrics_csv, pd.DataFrame):
        raw = metrics_csv
        source_name = "DataFrame eksperimen"
    else:
        csv_path = Path(metrics_csv)
        if not csv_path.exists():
            raise FileNotFoundError(csv_path)
        raw = pd.read_csv(csv_path)
        source_name = csv_path.name
    if metric not in raw.columns:
        raise ValueError(f"Metrik {metric!r} tidak tersedia di {source_name}.")
    if raw.empty:
        raise ValueError("Data metrik eksperimen kosong.")

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []
    images = sorted(raw["image"].dropna().astype(str).unique())
    windows = sorted(int(v) for v in raw["window_size"].dropna().unique())
    metric_label = METRIC_LABELS.get(metric, metric)
    axis_label = METRIC_AXIS_LABELS.get(metric, metric)
    lower_better = _metric_direction(metric)

    for image_name in images:
        image_rows = raw[raw["image"].astype(str) == image_name]
        for window in windows:
            frame = image_rows[image_rows["window_size"] == window].copy()
            if frame.empty:
                continue
            methods = [m for m in frame["filter"].dropna().astype(str).unique()]
            methods.sort(key=lambda m: list(FILTER_LABELS).index(m)
                         if m in FILTER_LABELS else 999)
            if not methods:
                continue

            context_title = f"{image_name} | Jendela {window}×{window}"
            filename_base = f"{_slug(image_name)}_jendela_{window}"

            gaussian_column, gaussian_label = _gaussian_parameter_info(frame)

            if noise_model == "mixed":
                gaussian_values = (sorted(float(v) for v in frame[gaussian_column].dropna().unique())
                                   if gaussian_column is not None else [])
                densities = sorted(float(v) for v in frame["density"].dropna().unique()) if "density" in frame else []
                if len(gaussian_values) > 1 and len(densities) > 1:
                    rows = frame.groupby(["filter", gaussian_column, "density"], dropna=False)[metric].mean().reset_index()
                    matrices: dict[str, np.ndarray] = {}
                    all_values: list[float] = []
                    for method in methods:
                        pivot = rows[rows["filter"] == method].pivot(index=gaussian_column, columns="density", values=metric)
                        matrix = pivot.reindex(index=gaussian_values, columns=densities).to_numpy(dtype=float)
                        matrices[method] = matrix
                        all_values.extend(matrix[np.isfinite(matrix)].ravel().tolist())
                    if all_values:
                        vmin, vmax = float(min(all_values)), float(max(all_values))
                        ncols = min(3, len(methods))
                        nrows = int(math.ceil(len(methods) / ncols))
                        fig, axes = plt.subplots(nrows, ncols,
                                                 figsize=(5.2 * ncols, 4.3 * nrows),
                                                 squeeze=False)
                        image_artist = None
                        for ax, method in zip(axes.ravel(), methods):
                            matrix = matrices[method]
                            image_artist = ax.imshow(matrix, aspect="auto", origin="lower",
                                                     cmap="viridis", vmin=vmin, vmax=vmax)
                            ax.set_title(FILTER_LABELS.get(method, method))
                            ax.set_xticks(range(len(densities)), [f"{v:g}" for v in densities])
                            ax.set_yticks(range(len(gaussian_values)), [f"{v:g}" for v in gaussian_values])
                            ax.set_xlabel("Densitas impuls Salt-and-Pepper (p)")
                            ax.set_ylabel(gaussian_label)
                            for ri in range(len(gaussian_values)):
                                for ci in range(len(densities)):
                                    value = matrix[ri, ci]
                                    if np.isfinite(value):
                                        ax.text(ci, ri, f"{value:.2f}", ha="center", va="center",
                                                fontsize=8, color="white" if vmax > vmin and value < (vmin + vmax) / 2 else "black")
                        for ax in axes.ravel()[len(methods):]:
                            ax.axis("off")
                        fig.suptitle(
                            f"{axis_label} — {context_title} — Mixed Noise (data aktual)",
                            fontsize=12, y=0.975, wrap=True,
                        )
                        fig.subplots_adjust(top=0.84, bottom=0.12, left=0.10,
                                            right=0.88, hspace=0.30, wspace=0.28)
                        if image_artist is not None:
                            colorbar_axis = fig.add_axes([0.91, 0.18, 0.014, 0.62])
                            fig.colorbar(image_artist, cax=colorbar_axis, label=axis_label)
                        path = out / f"heatmap_gangguan_campuran_{filename_base}_{METRIC_FILE_LABELS.get(metric, _slug(metric))}.png"
                        fig.savefig(path, dpi=170, bbox_inches="tight")
                        plt.close(fig)
                        generated.append(path)
                    continue

                # Mixed experiment with only one varied component: line chart.
                varying = ("density" if len(densities) > 1 else
                           gaussian_column if len(gaussian_values) > 1 else None)
                x_label = ("Densitas impuls Salt-and-Pepper (p)" if varying == "density"
                           else gaussian_label)
            elif noise_model == "gaussian":
                varying, x_label = gaussian_column, gaussian_label
            else:
                varying, x_label = PARAMETER_INFO.get(noise_model, (None, "Parameter noise"))
                if varying not in frame.columns:
                    varying = None

            if varying and frame[varying].dropna().nunique() > 1:
                grouped = frame.groupby([varying, "filter"], dropna=False)[metric].agg(["mean", "std"]).reset_index()
                fig, ax = plt.subplots(figsize=(9.2, 5.8))
                for method in methods:
                    part = grouped[grouped["filter"] == method].sort_values(varying)
                    if part.empty:
                        continue
                    yerr = part["std"].fillna(0.0).to_numpy()
                    ax.errorbar(part[varying], part["mean"], yerr=yerr,
                                marker="o", linewidth=1.8, capsize=3,
                                label=FILTER_LABELS.get(method, method))
                ax.set_xlabel(x_label, labelpad=9)
                ax.set_ylabel(axis_label, labelpad=10)
                ax.grid(True, linestyle=":", alpha=0.5)
                ax.legend(loc="best", frameon=True, framealpha=0.95)
                if lower_better:
                    ax.text(0.99, 0.02, "Nilai lebih rendah lebih baik", transform=ax.transAxes,
                            ha="right", va="bottom", fontsize=8)
                fig.suptitle(
                    f"Perubahan {axis_label} terhadap tingkat gangguan",
                    fontsize=13, y=0.975,
                )
                fig.text(0.5, 0.915, context_title + " · data eksperimen aktual",
                         ha="center", va="center", fontsize=9)
                fig.subplots_adjust(left=0.16, right=0.97, bottom=0.17, top=0.86)
                parameter_file_label = PARAMETER_FILE_LABELS.get(varying, _slug(varying))
                path = out / f"grafik_metrik_terhadap_{parameter_file_label}_{filename_base}_{METRIC_FILE_LABELS.get(metric, _slug(metric))}.png"
                fig.savefig(path, dpi=170, bbox_inches="tight")
                plt.close(fig)
                generated.append(path)
            else:
                # Single tested noise level: compare selected methods directly.
                grouped = frame.groupby("filter", dropna=False)[metric].agg(["mean", "std"]).reindex(methods)
                means = grouped["mean"].to_numpy(dtype=float)
                stds = grouped["std"].fillna(0.0).to_numpy(dtype=float)
                labels = [FILTER_LABELS.get(m, m) for m in methods]
                fig, ax = plt.subplots(figsize=(max(8.4, 1.45 * len(methods)), 6.0))
                ax.bar(range(len(methods)), means, yerr=stds, capsize=4)
                ax.set_xticks(range(len(methods)), labels, rotation=18, ha="right")
                ax.set_ylabel(axis_label, labelpad=10)
                ax.grid(True, axis="y", linestyle=":", alpha=0.5)
                if lower_better:
                    ax.text(0.99, 0.02, "Nilai lebih rendah lebih baik", transform=ax.transAxes,
                            ha="right", va="bottom", fontsize=8)
                # Use a concise title and move image/window information into a
                # separate subtitle; the y-axis label is intentionally short.
                fig.suptitle(
                    f"Perbandingan {axis_label} antaralgoritma",
                    fontsize=13, y=0.975,
                )
                fig.text(0.5, 0.915, context_title + " · satu kondisi aktual",
                         ha="center", va="center", fontsize=9)
                fig.subplots_adjust(left=0.16, right=0.98, bottom=0.25, top=0.86)
                path = out / f"perbandingan_algoritma_{filename_base}_{METRIC_FILE_LABELS.get(metric, _slug(metric))}.png"
                fig.savefig(path, dpi=170, bbox_inches="tight")
                plt.close(fig)
                generated.append(path)

    return generated



def generate_all_metric_figures(metrics_csv: str | Path, output_dir: str | Path,
                                noise_model: str) -> dict[str, list[Path]]:
    """Generate every available performance metric chart from one CSV read.

    The returned mapping is ordered according to METRIC_LABELS. Only metrics
    actually present in metrics_raw.csv are generated. This keeps the GUI from
    asking users to select a single metric and avoids repeated CSV loading.
    """
    csv_path = Path(metrics_csv)
    if not csv_path.exists():
        raise FileNotFoundError(csv_path)
    raw = pd.read_csv(csv_path)
    if raw.empty:
        raise ValueError("Data metrik eksperimen kosong.")

    output: dict[str, list[Path]] = {}
    for metric_key in METRIC_LABELS:
        if metric_key not in raw.columns:
            continue
        output[metric_key] = generate_metric_figures(
            raw, output_dir, noise_model=noise_model, metric=metric_key
        )
    if not output:
        raise ValueError("metrics_raw.csv tidak berisi kolom metrik yang dikenali.")
    return output


def generate_condition_diagnostics(condition_dir: str | Path,
                                   selected_filters: Iterable[str] | None = None,
                                   max_surface_side: int = 48,
                                   force: bool = False) -> dict[str, Path]:
    """Create actual-image luminance surface, intensity and residual histograms.

    The inputs are the exact first noisy realization and restored outputs saved
    by the current experiment condition folder. No new noise is generated.
    """
    folder = Path(condition_dir)
    original_path = folder / "original.png"
    noisy_path = folder / "noisy.png"
    if not original_path.exists() or not noisy_path.exists():
        raise FileNotFoundError("original.png/noisy.png tidak ditemukan pada folder kondisi.")

    if selected_filters is None:
        methods = [p.stem for p in folder.glob("*.png")
                   if p.stem not in {"original", "noisy", "comparison", "color_luminance_histogram"}
                   and not p.stem.endswith("_alpha_map")]
    else:
        methods = [m for m in selected_filters if (folder / f"{m}.png").exists()]

    surface_path = folder / "actual_rgb_luminance_surfaces.png"
    intensity_path = folder / "actual_rgb_luminance_histograms.png"
    residual_path = folder / "actual_rgb_residual_histograms.png"

    source_paths = [original_path, noisy_path] + [folder / f"{m}.png" for m in methods]
    newest_source = max(p.stat().st_mtime for p in source_paths)
    targets = [surface_path, intensity_path, residual_path]
    if not force and all(p.exists() and p.stat().st_mtime >= newest_source for p in targets):
        return {"surface": surface_path, "histogram": intensity_path, "residual": residual_path}

    original = load_rgb(original_path)
    noisy = load_rgb(noisy_path)
    if original.shape != noisy.shape:
        raise ValueError("Dimensi citra original dan noisy tidak sama.")
    outputs = {m: load_rgb(folder / f"{m}.png") for m in methods}
    if any(img.shape != original.shape for img in outputs.values()):
        raise ValueError("Salah satu hasil filter memiliki dimensi yang tidak cocok.")

    # Fig. 5/7-inspired panel, but using the actual RGB images and their luminance.
    items = [("Citra asli", original), ("Citra terkena noise", noisy)]
    items.extend((FILTER_LABELS.get(name, name), image) for name, image in outputs.items())
    count = len(items)
    fig = plt.figure(figsize=(12, max(4.0 * count, 8)))
    for row, (label, rgb) in enumerate(items, start=1):
        lum = _downsample_2d(_luminance(rgb), max_surface_side)
        yy, xx = np.mgrid[0:lum.shape[0], 0:lum.shape[1]]
        ax3d = fig.add_subplot(count, 2, (row - 1) * 2 + 1, projection="3d")
        stride = max(1, int(math.ceil(max(lum.shape) / 48)))
        ax3d.plot_surface(xx, yy, lum, rstride=stride, cstride=stride,
                          linewidth=0.15, antialiased=True, cmap="viridis")
        ax3d.set_title(f"{label} — permukaan luminansi aktual")
        ax3d.set_xlabel("Kolom (tersampel)")
        ax3d.set_ylabel("Baris (tersampel)")
        ax3d.set_zlabel("Luminansi")
        ax3d.set_zlim(0.0, 1.0)
        ax3d.view_init(elev=28, azim=-135)

        axh = fig.add_subplot(count, 2, (row - 1) * 2 + 2)
        axh.hist(_luminance(rgb).ravel(), bins=np.linspace(0, 1, 51),
                 color="#426A8C", edgecolor="white", linewidth=0.2)
        axh.set_xlim(0, 1)
        axh.set_xlabel("Luminansi")
        axh.set_ylabel("Frekuensi")
        axh.set_title(f"{label} — histogram aktual")
        axh.grid(axis="y", alpha=0.2)
    fig.suptitle("Permukaan 3-D dan histogram luminansi dari eksperimen RGB aktual",
                 fontsize=14, y=0.995)
    # 3-D axes are not fully compatible with tight_layout on all Matplotlib versions.
    fig.subplots_adjust(top=0.965, hspace=0.42, wspace=0.28)
    fig.savefig(surface_path, dpi=160, bbox_inches="tight")
    plt.close(fig)

    # Overlay histogram of actual luminance intensities.
    fig, ax = plt.subplots(figsize=(9, 5.2))
    max_histogram_height = 1.0
    for label, rgb in items:
        counts, _, _ = ax.hist(_luminance(rgb).ravel(), bins=np.linspace(0, 1, 61),
                               histtype="step", linewidth=1.7, label=label)
        if len(counts):
            max_histogram_height = max(max_histogram_height, float(np.max(counts)))
    ax.set_xlim(0, 1)
    ax.set_xlabel("Intensitas luminansi (0–1)")
    ax.set_ylabel("Jumlah piksel")
    ax.set_title("Distribusi intensitas luminansi dari citra aktual", pad=10)
    ax.grid(True, alpha=0.25)
    # Reserve a blank band above all histogram traces. The legend is inside
    # the chart frame, opaque, and cannot cover the histogram curves.
    ax.set_ylim(0, max_histogram_height * 1.62)
    ax.legend(
        loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=2,
        frameon=True, framealpha=0.97, facecolor="white", edgecolor="#888888",
        fontsize=8, columnspacing=1.2, handlelength=2.0,
    )
    fig.tight_layout()
    fig.savefig(intensity_path, dpi=170, bbox_inches="tight")
    plt.close(fig)

    # Residuals show the actual corruption and each filter's reconstruction error.
    original_l = _luminance(original)
    noisy_residual = _luminance(noisy) - original_l
    residual_items = [("Noisy − Original (noise residual)", noisy_residual)]
    for name, rgb in outputs.items():
        residual_items.append((f"{FILTER_LABELS.get(name, name)} − Original",
                               _luminance(rgb) - original_l))
    all_residuals = np.concatenate([a.ravel() for _, a in residual_items])
    finite = all_residuals[np.isfinite(all_residuals)]
    if finite.size:
        # Keep the full observed residual range so salt/pepper impulse tails
        # are not silently excluded from the histogram.
        bound = max(float(np.max(np.abs(finite))), 1e-4)
    else:
        bound = 0.1
    bins = np.linspace(-bound, bound, 81)
    fig, ax = plt.subplots(figsize=(9, 5.2))
    max_residual_histogram_height = 1.0
    for label, residual in residual_items:
        counts, _, _ = ax.hist(residual.ravel(), bins=bins,
                               histtype="step", linewidth=1.7, label=label)
        if len(counts):
            max_residual_histogram_height = max(
                max_residual_histogram_height, float(np.max(counts))
            )
    ax.set_xlabel("Residual luminansi (hasil restorasi − citra asli)")
    ax.set_ylabel("Jumlah piksel")
    ax.set_title("Distribusi residual dari citra aktual", pad=10)
    ax.grid(True, alpha=0.25)
    # Reserve a blank upper band INSIDE the axes for the legend. Since the
    # y-limit is expanded after plotting, bars stay below the legend box.
    ax.set_ylim(0, max_residual_histogram_height * 1.62)
    ax.legend(
        loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=2,
        frameon=True, framealpha=0.97, facecolor="white", edgecolor="#888888",
        fontsize=8, columnspacing=1.1, handlelength=2.0,
    )
    fig.tight_layout()
    fig.savefig(residual_path, dpi=170, bbox_inches="tight")
    plt.close(fig)

    return {"surface": surface_path, "histogram": intensity_path, "residual": residual_path}
