"""Command-line entry point for the Adaptive ATMF research project."""
from __future__ import annotations
import argparse

from adaptive_atmf.experiment import run_experiment
from adaptive_atmf.processing import FILTER_NAMES


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=("Benchmark adaptive alpha-trimmed mean filters on RGB images "
                     "under three synthetic noise models.")
    )
    parser.add_argument("--images", nargs="+", required=True,
                        help="One or more clean RGB image paths.")
    parser.add_argument("--noise", required=True,
                        choices=["gaussian", "salt_pepper", "mixed"])
    parser.add_argument("--output", default="results", help="Output directory.")
    parser.add_argument("--filters", nargs="+", default=list(FILTER_NAMES), choices=list(FILTER_NAMES))
    parser.add_argument("--window-sizes", nargs="+", type=int, default=[5])
    parser.add_argument("--repeats", type=int, default=3,
                        help="Independent noise realizations per condition.")
    parser.add_argument("--gaussian-variances", nargs="+", type=float,
                        default=[0.0004, 0.0025, 0.01, 0.0225],
                        help="Gaussian noise variance levels (sigma^2); used in mixed noise too.")
    parser.add_argument("--densities", nargs="+", type=float, default=[0.05, 0.10, 0.20, 0.30],
                        help="Total salt-and-pepper impulse density levels.")
    parser.add_argument("--alpha", type=float, default=0.20,
                        help="Fixed alpha for the non-adaptive ATMF baseline.")
    parser.add_argument("--threshold", type=float, default=0.5,
                        help="Symmetry threshold T for the proposed filter.")
    parser.add_argument("--jaeckel-alpha-min", type=float, default=0.15)
    parser.add_argument("--jaeckel-alpha-max", type=float, default=0.45)
    parser.add_argument("--variance-mode", choices=["estimated", "oracle"], default="estimated",
                        help="Taguchi variance: MAD-estimated (recommended) or synthetic oracle.")
    parser.add_argument("--mad-windows", type=int, default=500,
                        help="Number of local windows used for each channel's MAD estimate.")
    parser.add_argument("--batch-rows", type=int, default=32,
                        help="Rows processed per batch to bound memory use.")
    parser.add_argument("--seed", type=int, default=2026,
                        help="Base random seed for reproducibility.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    raw, summary = run_experiment(
        image_paths=args.images,
        noise=args.noise,
        output_dir=args.output,
        filters=args.filters,
        window_sizes=args.window_sizes,
        repeats=args.repeats,
        gaussian_variances=args.gaussian_variances,
        densities=args.densities,
        alpha=args.alpha,
        threshold=args.threshold,
        jaeckel_alpha_min=args.jaeckel_alpha_min,
        jaeckel_alpha_max=args.jaeckel_alpha_max,
        variance_mode=args.variance_mode,
        mad_windows=args.mad_windows,
        batch_rows=args.batch_rows,
        seed=args.seed,
    )
    ranking = raw.groupby("filter")[["PSNR_dB", "SSIM", "MSE", "runtime_seconds"]].mean()
    ranking = ranking.sort_values("PSNR_dB", ascending=False)
    print("\nMean performance across all executed conditions (descriptive only):")
    print(ranking.to_string(float_format=lambda value: f"{value:.5f}"))
    print(f"\nSaved {len(raw)} per-run records and {len(summary)} summary groups.")
    print(f"Output directory: {args.output}")


if __name__ == "__main__":
    main()
