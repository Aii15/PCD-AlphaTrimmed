"""Fast unit tests for the research implementation (run: python -m unittest discover -s tests)."""
import unittest
import contextlib
import io
import numpy as np

from adaptive_atmf.noise_models import NoiseConfig, generate_noise
from adaptive_atmf.filters.baselines import fixed_alpha_trimmed_mean
from adaptive_atmf.filters.proposed import proposed_symmetry_filter
from adaptive_atmf.filters.jaeckel import jaeckel_filter
from adaptive_atmf.filters.taguchi import taguchi_filter
from adaptive_atmf.processing import filter_rgb, filter_channel
from adaptive_atmf.variance import estimate_noise_variance_mad
from adaptive_atmf.metrics import mse, psnr, ssim, snr
from adaptive_atmf.filters.accelerated import NUMBA_AVAILABLE, filter_channel_numba


class NoiseModelTests(unittest.TestCase):
    def setUp(self):
        self.image = np.full((20, 24, 3), 0.4, dtype=np.float32)

    def test_known_noise_variance_formulas(self):
        gaussian = generate_noise(self.image, NoiseConfig("gaussian", sigma_squared=0.04),
                                  np.random.default_rng(1))
        salt_pepper = generate_noise(self.image, NoiseConfig("salt_pepper", density=0.1),
                                     np.random.default_rng(2))
        mixed = generate_noise(self.image, NoiseConfig("mixed", sigma_squared=0.04, density=0.1),
                               np.random.default_rng(3))
        self.assertTrue(np.allclose(gaussian.variance_map, 0.04))
        self.assertTrue(np.all(salt_pepper.variance_map >= 0))
        self.assertNotIn("sigma_squared", salt_pepper.metadata)
        self.assertTrue(np.all(mixed.variance_map >= 0))
        self.assertEqual(gaussian.metadata["sigma_squared"], 0.04)
        self.assertAlmostEqual(gaussian.metadata["sigma_standard_deviation_derived"], 0.2)

    def test_variance_input_is_converted_to_standard_deviation_exactly_once(self):
        variance = 0.0025
        seed = 4321
        expected_noise = np.random.default_rng(seed).normal(
            loc=0.0, scale=np.sqrt(variance), size=self.image.shape
        ).astype(np.float32)
        result = generate_noise(
            self.image,
            NoiseConfig("gaussian", sigma_squared=variance, clip=False),
            np.random.default_rng(seed),
        )
        self.assertTrue(np.allclose(result.image, self.image + expected_noise))
        self.assertTrue(np.allclose(result.variance_map, variance))

    def test_invalid_gaussian_variance_is_rejected(self):
        for value in (-0.1, float("nan"), float("inf")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    NoiseConfig("gaussian", sigma_squared=value).validate()

    def test_removed_noise_models_are_rejected(self):
        for removed in ("speckle", "poisson", "uniform"):
            with self.subTest(model=removed):
                with self.assertRaises(ValueError):
                    NoiseConfig(removed).validate()

    def test_vectorized_mad_estimator_matches_scalar_reference(self):
        channel = np.random.default_rng(77).uniform(0.0, 1.0, (18, 21)).astype(np.float32)
        window = 5
        samples = 120
        seed = 901
        actual = estimate_noise_variance_mad(channel, window, samples, seed)

        radius = window // 2
        padded = np.pad(channel.astype(np.float64), ((radius, radius), (radius, radius)), mode="reflect")
        rng = np.random.default_rng(seed)
        rows = rng.integers(0, channel.shape[0], size=samples)
        cols = rng.integers(0, channel.shape[1], size=samples)
        local_scales = []
        for row, col in zip(rows, cols):
            patch = padded[row:row + window, col:col + window]
            local_scales.append(1.483 * np.median(np.abs(patch - np.median(patch))))
        expected = float(np.median(local_scales) ** 2)
        self.assertAlmostEqual(actual, expected, places=12)

    def test_all_supported_noise_models_return_valid_images_and_variances(self):
        configs = [
            NoiseConfig("gaussian", sigma_squared=0.0025),
            NoiseConfig("salt_pepper", density=0.1),
            NoiseConfig("mixed", sigma_squared=0.0025, density=0.1),
        ]
        for i, config in enumerate(configs):
            with self.subTest(model=config.name):
                result = generate_noise(self.image, config, np.random.default_rng(100 + i))
                self.assertEqual(result.image.shape, self.image.shape)
                self.assertEqual(result.variance_map.shape, self.image.shape)
                self.assertTrue(np.isfinite(result.image).all())
                self.assertTrue((result.image >= 0).all() and (result.image <= 1).all())
                self.assertTrue((result.variance_map >= 0).all())


class ExperimentConfigurationTests(unittest.TestCase):
    def test_only_three_noise_models_generate_conditions(self):
        from adaptive_atmf.experiment import build_conditions
        self.assertEqual(build_conditions("gaussian", [0.0004, 0.0025], [0.1]),
                         [{"sigma_squared": 0.0004}, {"sigma_squared": 0.0025}])
        self.assertEqual(build_conditions("salt_pepper", [0.02], [0.1, 0.2]),
                         [{"density": 0.1}, {"density": 0.2}])
        self.assertEqual(build_conditions("mixed", [0.0004, 0.0025], [0.1, 0.2]), [
            {"sigma_squared": 0.0004, "density": 0.1},
            {"sigma_squared": 0.0004, "density": 0.2},
            {"sigma_squared": 0.0025, "density": 0.1},
            {"sigma_squared": 0.0025, "density": 0.2},
        ])
        for removed in ("speckle", "poisson", "uniform"):
            with self.subTest(model=removed):
                with self.assertRaises(ValueError):
                    build_conditions(removed, [0.0025], [0.1])


class ExperimentRunnerIntegrationTests(unittest.TestCase):
    def test_gaussian_and_mixed_runs_export_variance_parameter_consistently(self):
        import json
        import tempfile
        from pathlib import Path
        from PIL import Image
        from adaptive_atmf.experiment import run_experiment

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rgb = np.random.default_rng(765).uniform(0.15, 0.85, (20, 24, 3))
            image_path = root / "test_rgb.png"
            Image.fromarray(np.uint8(np.round(rgb * 255))).save(image_path)

            cases = [
                ("gaussian", [0.0004, 0.0025], [], ["mean"], "estimated"),
                ("mixed", [0.0025], [0.10], ["taguchi"], "oracle"),
            ]
            for noise, variances, densities, filters, variance_mode in cases:
                output_dir = root / f"output_{noise}"
                raw, summary = run_experiment(
                    image_paths=[str(image_path)],
                    noise=noise,
                    output_dir=str(output_dir),
                    filters=filters,
                    window_sizes=[3],
                    repeats=1,
                    gaussian_variances=variances,
                    densities=densities,
                    variance_mode=variance_mode,
                    mad_windows=20,
                    batch_rows=8,
                    seed=42,
                )
                with self.subTest(noise=noise):
                    self.assertIn("sigma_squared", raw.columns)
                    self.assertNotIn("sigma", raw.columns)
                    self.assertEqual(set(raw["sigma_squared"].dropna()), set(variances))
                    self.assertFalse(summary.empty)
                    condition_files = list(output_dir.rglob("condition.json"))
                    self.assertEqual(len(condition_files), len(variances) if noise == "gaussian" else 1)
                    for condition_file in condition_files:
                        metadata = json.loads(condition_file.read_text(encoding="utf-8"))
                        variance = metadata["noise"]["sigma_squared"]
                        self.assertAlmostEqual(metadata["noise"]["sigma_standard_deviation_derived"] ** 2, variance)
                    if noise == "gaussian":
                        self.assertTrue((output_dir / "plot_psnr_vs_sigma_squared.png").exists())
                    self.assertTrue((output_dir / "metrics_raw.csv").exists())
                    self.assertTrue((output_dir / "metrics_summary.csv").exists())


class FilterTests(unittest.TestCase):
    def test_fixed_trimmed_mean_rejects_extreme_values(self):
        samples = np.array([[0, 1, 2, 3, 4, 5, 6, 7, 100]], dtype=float)
        value, _ = fixed_alpha_trimmed_mean(samples, alpha=0.22)
        self.assertLess(value[0], 10)

    def test_proposed_filter_returns_finite_values_and_alpha(self):
        patches = np.array([
            [0.40, 0.41, 0.42, 0.43, 0.44, 0.45, 0.46, 0.47, 0.48],
            [0.00, 0.00, 0.00, 0.45, 0.46, 0.47, 1.00, 1.00, 1.00],
        ])
        values, alphas = proposed_symmetry_filter(patches, threshold=0.5)
        self.assertTrue(np.isfinite(values).all())
        self.assertTrue(np.isfinite(alphas).all())
        self.assertTrue(((alphas >= 1/9) & (alphas < 0.5)).all())

    def test_proposed_symmetric_samples_choose_smallest_candidate_alpha(self):
        # All adjacent central means are equal for this symmetric neighborhood.
        patch = np.array([[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]])
        values, alphas = proposed_symmetry_filter(patch, threshold=0.5)
        self.assertAlmostEqual(values[0], 0.5, places=12)
        self.assertAlmostEqual(alphas[0], 1/9, places=12)

    def test_jaeckel_and_taguchi_are_finite(self):
        patches = np.sort(np.random.default_rng(7).uniform(0, 1, (30, 25)), axis=1)
        j_values, j_alpha = jaeckel_filter(patches)
        t_values, t_alpha = taguchi_filter(patches, local_noise_variance=0.01)
        self.assertTrue(np.isfinite(j_values).all())
        self.assertTrue(np.isfinite(t_values).all())
        self.assertTrue(((j_alpha >= 0.15) & (j_alpha <= 0.45)).all())
        self.assertTrue(((t_alpha >= 0) & (t_alpha < 0.5)).all())

    def test_taguchi_alpha_reacts_to_noise_variance(self):
        constant = np.full((1, 9), 0.4, dtype=float)
        _, alpha_noise_dominant = taguchi_filter(constant, local_noise_variance=0.1)
        self.assertTrue(np.allclose(alpha_noise_dominant, 0.0))
        varying = np.array([[0.0, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 0.95, 1.0]])
        _, alpha_signal_active = taguchi_filter(varying, local_noise_variance=0.0)
        self.assertGreater(alpha_signal_active[0], 0.4)


    @unittest.skipUnless(NUMBA_AVAILABLE, "Numba backend is optional")
    def test_numba_backend_matches_numpy_reference(self):
        channel = np.random.default_rng(321).uniform(0.05, 0.95, (22, 23)).astype(np.float32)
        for method in ("taguchi", "jaeckel", "proposed"):
            variance = 0.012 if method == "taguchi" else None
            fast_image, fast_alpha = filter_channel_numba(
                channel, method, window_size=5, noise_variance=variance
            )
            reference_image, reference_alpha = filter_channel(
                channel, method, window_size=5, noise_variance=variance,
                use_acceleration=False
            )
            with self.subTest(method=method):
                self.assertTrue(np.allclose(fast_image, reference_image, atol=1e-6))
                self.assertTrue(np.allclose(fast_alpha, reference_alpha, atol=1e-6))

    def test_fixed_atmf_rejects_invalid_alpha(self):
        channel = np.random.default_rng(1).uniform(0, 1, (5, 5)).astype(np.float32)
        with self.assertRaises(ValueError):
            filter_channel(channel, "fixed_atmf", window_size=3, alpha=0.5)

    def test_baseline_filters_use_correct_unsorted_window_statistics(self):
        image = np.arange(25, dtype=np.float32).reshape(5, 5) / 24.0
        center_patch = image[1:4, 1:4].ravel()
        ordered = np.sort(center_patch)

        mean_image, _ = filter_channel(image, "mean", window_size=3, use_acceleration=False)
        median_image, _ = filter_channel(image, "median", window_size=3, use_acceleration=False)
        trimmed_image, _ = filter_channel(image, "fixed_atmf", window_size=3,
                                           alpha=0.22, use_acceleration=False)

        self.assertAlmostEqual(float(mean_image[2, 2]), float(np.mean(center_patch)), places=6)
        self.assertAlmostEqual(float(median_image[2, 2]), float(np.median(center_patch)), places=6)
        self.assertAlmostEqual(float(trimmed_image[2, 2]), float(np.mean(ordered[1:-1])), places=6)

    def test_rgb_filter_dispatch(self):
        image = np.random.default_rng(5).uniform(0, 1, (18, 19, 3)).astype(np.float32)
        for method in ("mean", "median", "fixed_atmf", "taguchi", "jaeckel", "proposed"):
            with self.subTest(method=method):
                kwargs = {"noise_variance": np.array([0.01, 0.01, 0.01])} if method == "taguchi" else {}
                result = filter_rgb(image, method, window_size=3, batch_rows=5, **kwargs)
                self.assertEqual(result.image.shape, image.shape)
                self.assertEqual(result.alpha_map.shape, image.shape)
                self.assertTrue(np.isfinite(result.image).all())
                self.assertTrue((result.image >= 0).all() and (result.image <= 1).all())


class MetricTests(unittest.TestCase):
    def test_perfect_reconstruction(self):
        image = np.random.default_rng(9).uniform(0, 1, (12, 13, 3))
        self.assertEqual(mse(image, image), 0.0)
        self.assertTrue(np.isinf(psnr(image, image)))
        self.assertTrue(np.isinf(snr(image, image)))
        self.assertAlmostEqual(ssim(image, image), 1.0, places=6)

    def test_paper_snr_is_distinct_and_finite_for_noisy_rgb(self):
        reference = np.full((8, 9, 3), 0.5, dtype=np.float64)
        restored = np.clip(reference + 0.05, 0, 1)
        value = snr(reference, restored)
        self.assertTrue(np.isfinite(value))
        self.assertGreater(value, 0.0)


class ActualDiagnosticTests(unittest.TestCase):
    def test_metric_figure_keeps_legacy_sigma_csv_interpreted_as_standard_deviation(self):
        import tempfile
        import pandas as pd
        from pathlib import Path
        from adaptive_atmf.actual_diagnostics import generate_metric_figures

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = []
            for method in ("mean", "proposed"):
                for old_sigma in (0.02, 0.05):
                    rows.append({
                        "image": "legacy_rgb", "noise_model": "gaussian",
                        "sigma": old_sigma, "window_size": 3,
                        "filter": method, "SNR_dB": 20.0 - old_sigma,
                    })
            figure_paths = generate_metric_figures(
                pd.DataFrame(rows), root / "legacy_plots", "gaussian", "SNR_dB"
            )
            self.assertEqual(len(figure_paths), 1)
            self.assertIn("simpangan_baku_derau_data_lama", figure_paths[0].name)
            self.assertTrue(figure_paths[0].exists())

    def test_cli_exposes_gaussian_variance_as_the_only_noise_parameter(self):
        from main import build_parser
        parser = build_parser()
        parsed = parser.parse_args(["--images", "example.png", "--noise", "gaussian"])
        self.assertEqual(parsed.gaussian_variances, [0.0004, 0.0025, 0.01, 0.0225])
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                parser.parse_args(["--images", "example.png", "--noise", "gaussian", "--sigmas", "0.05"])

    def test_metric_figure_uses_actual_mixed_experiment_rows(self):
        import tempfile
        import pandas as pd
        from pathlib import Path
        from adaptive_atmf.actual_diagnostics import generate_metric_figures

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = []
            for method, offset in (("mean", 0.0), ("proposed", 1.0)):
                for sigma_squared in (0.0004, 0.0025):
                    for density in (0.05, 0.10):
                        for repeat in (1, 2):
                            rows.append({
                                "image": "unit_rgb", "noise_model": "mixed",
                                "sigma_squared": sigma_squared, "density": density,
                                "window_size": 3, "filter": method,
                                "repeat": repeat, "SNR_dB": 20.0 + offset - sigma_squared * 10 - density * 5,
                            })
            csv_path = root / "metrics_raw.csv"
            pd.DataFrame(rows).to_csv(csv_path, index=False)
            figures = generate_metric_figures(csv_path, root / "plots", "mixed", "SNR_dB")
            self.assertEqual(len(figures), 1)
            self.assertTrue(figures[0].exists())
            self.assertIn("heatmap_gangguan_campuran", figures[0].name)

    def test_generate_all_available_metric_figures_without_metric_picker(self):
        import tempfile
        import pandas as pd
        from pathlib import Path
        from adaptive_atmf.actual_diagnostics import generate_all_metric_figures, METRIC_LABELS

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = []
            metric_keys = list(METRIC_LABELS)
            for method_index, method in enumerate(("mean", "proposed")):
                for sigma_squared in (0.0004, 0.0036):
                    for repeat in (1, 2):
                        row = {
                            "image": "unit_rgb", "noise_model": "gaussian",
                            "sigma_squared": sigma_squared, "window_size": 3,
                            "filter": method, "repeat": repeat,
                        }
                        row.update({
                            "SNR_dB": 22.0 - sigma_squared * 10 - method_index,
                            "PSNR_dB": 30.0 - sigma_squared * 10 - method_index,
                            "SSIM": 0.95 - sigma_squared - method_index * 0.01,
                            "MSE": 0.001 + sigma_squared * 0.01 + method_index * 0.0001,
                            "MAE": 0.01 + sigma_squared * 0.1 + method_index * 0.001,
                            "runtime_seconds": 0.02 + sigma_squared + method_index * 0.005,
                        })
                        rows.append(row)
            csv_path = root / "metrics_raw.csv"
            pd.DataFrame(rows).to_csv(csv_path, index=False)

            result = generate_all_metric_figures(csv_path, root / "plots", "gaussian")
            from adaptive_atmf.actual_diagnostics import METRIC_AXIS_LABELS
            self.assertEqual(METRIC_AXIS_LABELS["SNR_dB"], "SNR (dB; Pers. 16)")
            self.assertLess(len(METRIC_AXIS_LABELS["SNR_dB"]), 24)
            self.assertEqual(list(result), metric_keys)
            self.assertEqual(sum(len(paths) for paths in result.values()), len(metric_keys))
            for metric, paths in result.items():
                with self.subTest(metric=metric):
                    self.assertEqual(len(paths), 1)
                    self.assertTrue(paths[0].exists())
                    self.assertTrue(paths[0].name.endswith(f"_{__import__('adaptive_atmf.actual_diagnostics', fromlist=['METRIC_FILE_LABELS']).METRIC_FILE_LABELS[metric]}.png"))

    def test_actual_condition_surface_histogram_uses_saved_rgb_images(self):
        import tempfile
        from pathlib import Path
        from adaptive_atmf.image_io import save_rgb
        from adaptive_atmf.actual_diagnostics import generate_condition_diagnostics

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            clean = np.zeros((20, 22, 3), dtype=np.float32)
            clean[5:15, 5:17, :] = 0.8
            noisy = np.clip(clean + np.random.default_rng(10).normal(0, 0.05, clean.shape), 0, 1)
            restored = np.clip(clean + 0.01, 0, 1)
            save_rgb(folder / "original.png", clean)
            save_rgb(folder / "noisy.png", noisy)
            save_rgb(folder / "proposed.png", restored)
            paths = generate_condition_diagnostics(folder, ["proposed"], max_surface_side=16)
            self.assertTrue(all(path.exists() for path in paths.values()))


if __name__ == "__main__":
    unittest.main()
