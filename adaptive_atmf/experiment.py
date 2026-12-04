"""Reproducible experiment runner for comparing RGB denoising algorithms."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd

from .image_io import load_rgb, save_rgb
from .noise_models import NoiseConfig, generate_noise
from .variance import estimate_rgb_noise_variance_mad
from .processing import FILTER_NAMES, filter_rgb
from .metrics import calculate_metrics
from .visualization import save_image_montage, save_metric_plot
from .diagnostics import save_rgb_luminance_histogram


def _slug(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("_")


def build_conditions(noise: str, gaussian_variances: list[float],
                     densities: list[float]) -> list[dict[str, float]]:
    """Build conditions using Gaussian variance (sigma squared) as the input."""
    if noise in ("gaussian", "mixed"):
        if not gaussian_variances:
            raise ValueError("Provide at least one Gaussian noise variance (sigma_squared).")
        if any(not np.isfinite(value) or value < 0 for value in gaussian_variances):
            raise ValueError("Gaussian noise variances must be finite and >= 0.")
    if noise in ("salt_pepper", "mixed"):
        if not densities:
            raise ValueError("Provide at least one impulse density.")
        if any(not np.isfinite(value) or not 0 <= value <= 1 for value in densities):
            raise ValueError("Impulse densities must be finite and in [0, 1].")
    if noise == "gaussian":
        return [{"sigma_squared": float(value)} for value in gaussian_variances]
    if noise == "salt_pepper":
        return [{"density": float(value)} for value in densities]
    if noise == "mixed":
        return [{"sigma_squared": float(variance), "density": float(density)}
                for variance in gaussian_variances for density in densities]
    raise ValueError(
        f"Unknown noise model: {noise}. Supported models: gaussian, salt_pepper, mixed"
    )


def _condition_config(noise: str, parameters: dict[str, float]) -> NoiseConfig:
    return NoiseConfig(name=noise, **parameters)


def run_experiment(
    image_paths: list[str],
    noise: str,
    output_dir: str,
    filters: list[str],
    window_sizes: list[int],
    repeats: int,
    gaussian_variances: list[float],
    densities: list[float],
    alpha: float = 0.20,
    threshold: float = 0.5,
    jaeckel_alpha_min: float = 0.15,
    jaeckel_alpha_max: float = 0.45,
    variance_mode: str = "estimated",
    mad_windows: int = 500,
    batch_rows: int = 32,
    seed: int = 2026,
    progress_callback: Callable[[int, int, str], None] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run paired comparisons: each filter sees the same noisy realization.

    variance_mode='estimated' uses the paper-inspired local-MAD estimate.
    variance_mode='oracle' passes analytic conditional noise variance maps from
    the synthetic corruption process. Oracle is useful as an upper-bound
    ablation, but it is not a blind real-world denoising setting and must be
    explicitly labeled in reported results.
    """
    if not image_paths:
        raise ValueError("Provide at least one input image.")
    if not filters or any(name not in FILTER_NAMES for name in filters):
        raise ValueError(f"filters must be drawn from {FILTER_NAMES}")
    if repeats < 1:
        raise ValueError("repeats must be >= 1")
    if variance_mode not in ("estimated", "oracle"):
        raise ValueError("variance_mode must be estimated or oracle")
    for size in window_sizes:
        if size < 3 or size % 2 == 0:
            raise ValueError("All window sizes must be odd integers >= 3")

    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    conditions = build_conditions(noise, gaussian_variances, densities)
    rows: list[dict[str, Any]] = []
    total_jobs = len(image_paths) * len(conditions) * len(window_sizes) * repeats * len(filters)
    completed_jobs = 0
    if progress_callback is not None:
        progress_callback(0, total_jobs, "Menyiapkan kombinasi eksperimen")

    for image_index, image_path in enumerate(image_paths):
        clean = load_rgb(image_path)
        image_name = Path(image_path).stem
        for condition_index, params in enumerate(conditions):
            config = _condition_config(noise, params)
            param_label = "_".join(f"{k}-{v:g}" for k, v in params.items())
            for window_size in window_sizes:
                condition_folder = root / _slug(image_name) / noise / _slug(param_label) / f"window_{window_size}"
                condition_folder.mkdir(parents=True, exist_ok=True)
                first_metadata = None

                for repeat in range(repeats):
                    # Keep the same noisy realization across window sizes for
                    # the same image/condition/repeat; only the filter/window
                    # changes. This avoids confounding window-size comparisons.
                    run_seed = seed + image_index * 1_000_000 + condition_index * 10_000 + repeat
                    rng = np.random.default_rng(run_seed)
                    noise_result = generate_noise(clean, config, rng)
                    noisy = noise_result.image

                    variance_estimation_seconds = 0.0
                    taguchi_variance = None
                    if "taguchi" in filters:
                        if variance_mode == "estimated":
                            variance_start = time.perf_counter()
                            taguchi_variance = estimate_rgb_noise_variance_mad(
                                noisy, window_size=max(3, window_size if window_size % 2 else window_size + 1),
                                number_of_windows=mad_windows, seed=run_seed
                            )
                            variance_estimation_seconds = time.perf_counter() - variance_start
                        else:
                            taguchi_variance = noise_result.variance_map

                    outputs_for_first = {}
                    for method in filters:
                        start_time = time.perf_counter()
                        result = filter_rgb(
                            noisy, method, window_size=window_size, alpha=alpha,
                            threshold=threshold, noise_variance=taguchi_variance,
                            jaeckel_alpha_min=jaeckel_alpha_min,
                            jaeckel_alpha_max=jaeckel_alpha_max,
                            batch_rows=batch_rows,
                        )
                        filter_elapsed = time.perf_counter() - start_time
                        # Include MAD estimation in Taguchi's end-to-end runtime.
                        # Other filters do not require this preprocessing step.
                        elapsed = filter_elapsed + (variance_estimation_seconds
                                                     if method == "taguchi" and variance_mode == "estimated"
                                                     else 0.0)
                        quality = calculate_metrics(clean, result.image)
                        row = {
                            "image": image_name,
                            "noise_model": noise,
                            **params,
                            "window_size": window_size,
                            "repeat": repeat + 1,
                            "seed": run_seed,
                            "filter": method,
                            "runtime_seconds": elapsed,
                            "filter_runtime_seconds": filter_elapsed,
                            "variance_estimation_seconds": variance_estimation_seconds,
                            "variance_mode": variance_mode,
                            "taguchi_variance_R": (np.nan if taguchi_variance is None else
                                (float(taguchi_variance[0]) if variance_mode == "estimated"
                                 else float(np.mean(taguchi_variance[:, :, 0])))),
                            "taguchi_variance_G": (np.nan if taguchi_variance is None else
                                (float(taguchi_variance[1]) if variance_mode == "estimated"
                                 else float(np.mean(taguchi_variance[:, :, 1])))),
                            "taguchi_variance_B": (np.nan if taguchi_variance is None else
                                (float(taguchi_variance[2]) if variance_mode == "estimated"
                                 else float(np.mean(taguchi_variance[:, :, 2])))),
                            **quality,
                        }
                        rows.append(row)
                        completed_jobs += 1
                        if progress_callback is not None:
                            progress_callback(completed_jobs, total_jobs,
                                f"{image_name} | {noise} | window {window_size} | {method}")
                        if repeat == 0:
                            outputs_for_first[method] = result.image
                            save_rgb(condition_folder / f"{method}.png", result.image)
                            save_rgb(condition_folder / f"{method}_alpha_map.png", np.repeat(
                                np.mean(result.alpha_map, axis=2, keepdims=True), 3, axis=2
                            ))
                    if repeat == 0:
                        first_outputs = outputs_for_first
                        first_noisy = noisy
                        first_metadata = noise_result.metadata
                        save_rgb(condition_folder / "original.png", clean)
                        save_rgb(condition_folder / "noisy.png", noisy)
                        save_image_montage(clean, noisy, first_outputs,
                                           condition_folder / "comparison.png")
                        save_rgb_luminance_histogram(
                            clean, noisy, first_outputs,
                            condition_folder / "color_luminance_histogram.png"
                        )
                        with (condition_folder / "condition.json").open("w", encoding="utf-8") as f:
                            json.dump({
                                "noise": first_metadata,
                                "window_size": window_size,
                                "variance_mode": variance_mode,
                                "seed": run_seed,
                                "filters": filters,
                                "alpha_fixed_atmf": alpha,
                                "proposed_threshold_T": threshold,
                                "jaeckel_alpha_interval": [jaeckel_alpha_min, jaeckel_alpha_max],
                                "color_strategy": "independent R/G/B channel filtering",
                            }, f, indent=2)

    raw = pd.DataFrame(rows)
    raw_path = root / "metrics_raw.csv"
    raw.to_csv(raw_path, index=False)

    grouping = [c for c in ["image", "noise_model", "sigma_squared", "density",
                             "window_size", "filter", "variance_mode"]
                if c in raw.columns]
    metric_columns = ["MSE", "MAE", "PSNR_dB", "SNR_dB", "SSIM", "runtime_seconds",
                      "filter_runtime_seconds", "variance_estimation_seconds"]
    summary = raw.groupby(grouping, dropna=False)[metric_columns].agg(["mean", "std"]).reset_index()
    # Flatten the MultiIndex column labels for easy spreadsheet handling.
    summary.columns = ["_".join(str(part) for part in col if part != "") if isinstance(col, tuple) else str(col)
                       for col in summary.columns]
    summary_path = root / "metrics_summary.csv"
    summary.to_csv(summary_path, index=False)

    # Create simple metric plots when one noise parameter varies.
    for parameter in ("sigma_squared", "density", "window_size"):
        if parameter in raw.columns and raw[parameter].notna().any() and raw[parameter].nunique() > 1:
            grouped = raw.groupby([parameter, "filter"], dropna=False)[metric_columns].mean().reset_index()
            grouped = grouped.rename(columns={"PSNR_dB": "PSNR_dB_mean"})
            save_metric_plot(grouped, parameter, "PSNR_dB", root / f"plot_psnr_vs_{parameter}.png")

    with (root / "run_manifest.json").open("w", encoding="utf-8") as f:
        json.dump({
            "images": image_paths,
            "noise_model": noise,
            "conditions": conditions,
            "filters": filters,
            "window_sizes": window_sizes,
            "repeats": repeats,
            "variance_mode": variance_mode,
            "seed_base": seed,
            "output_files": [str(raw_path), str(summary_path)],
        }, f, indent=2)
    return raw, summary
