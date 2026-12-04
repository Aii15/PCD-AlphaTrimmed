"""Tests for readable GUI table and condition labels."""
import sys
import types
import unittest
from pathlib import Path

import pandas as pd

# The GUI module imports Streamlit, but these tests exercise pure formatting
# helpers only; no Streamlit server or UI runtime is required.
sys.modules.setdefault("streamlit", types.ModuleType("streamlit"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import make_friendly_table, describe_condition_path, NOISE_DESCRIPTIONS, parse_float_list


class FriendlyLabelTests(unittest.TestCase):
    def test_metric_and_summary_columns_are_human_readable(self):
        frame = pd.DataFrame({
            "filter": ["proposed"],
            "SNR_dB_mean": [24.2],
            "SNR_dB_std": [0.04],
            "PSNR_dB_mean": [33.1],
            "runtime_seconds_mean": [0.12],
        })
        shown = make_friendly_table(frame)
        self.assertIn("Algoritma", shown.columns)
        self.assertIn("Rata-rata SNR (Pers. 16, dB)", shown.columns)
        self.assertIn("Simpangan baku SNR (Pers. 16, dB)", shown.columns)
        self.assertEqual(shown.loc[0, "Algoritma"], "Proposed Adaptive ATMF")

    def test_noise_and_seed_columns_are_human_readable(self):
        frame = pd.DataFrame({
            "noise_model": ["salt_pepper"],
            "sigma_squared": [0.0025],
            "density": [0.1],
            "seed": [2026],
            "variance_mode": ["estimated"],
        })
        shown = make_friendly_table(frame)
        self.assertEqual(shown.loc[0, "Model gangguan"], "Salt-and-Pepper")
        self.assertEqual(shown.loc[0, "Metode estimasi varians Taguchi"], "Estimasi robust MAD")
        self.assertIn("Densitas impuls (p)", shown.columns)
        self.assertIn("Varians derau Gaussian (σ²)", shown.columns)


    def test_every_supported_noise_model_has_an_explanation_for_accordion(self):
        self.assertEqual(set(NOISE_DESCRIPTIONS), {
            "gaussian", "salt_pepper", "mixed"
        })
        self.assertTrue(all(isinstance(text, str) and len(text) > 40
                            for text in NOISE_DESCRIPTIONS.values()))
        self.assertIn("varians derau σ²", NOISE_DESCRIPTIONS["gaussian"])

    def test_gui_uses_collapsible_explanations_for_noise_and_filter_parameters(self):
        app_source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn('with st.expander(f"Penjelasan: {noise_label}"', app_source)
        for title in (
            "Penjelasan: ukuran jendela",
            "Penjelasan: alpha Fixed ATMF",
            "Penjelasan: threshold T Proposed",
            "Penjelasan: rentang alpha Jaeckel",
            "Penjelasan: metode estimasi varians Taguchi",
            "Penjelasan: jumlah sampel MAD",
        ):
            with self.subTest(title=title):
                self.assertIn(f'with st.expander("{title}"', app_source)

    def test_parameter_parser_rejects_non_finite_values(self):
        for bad_value in ("nan", "inf", "-inf"):
            with self.subTest(value=bad_value):
                with self.assertRaises(ValueError):
                    parse_float_list(bad_value, "Varians Gaussian")
        self.assertEqual(parse_float_list("0.0004, 0.0025", "Varians Gaussian"), [0.0004, 0.0025])

    def test_new_and_legacy_condition_paths_are_descriptive(self):
        label = describe_condition_path(Path("peppers/gaussian/sigma_squared-0.0025/window_5"))
        self.assertIn("peppers", label)
        self.assertIn("Gaussian", label)
        self.assertIn("Varians derau Gaussian: 0.0025", label)
        self.assertIn("Jendela 5×5", label)
        legacy = describe_condition_path(Path("peppers/gaussian/sigma-0.05/window_5"))
        self.assertIn("Simpangan baku derau (data lama): 0.05", legacy)


if __name__ == "__main__":
    unittest.main()


class RemovedNoiseCleanupTests(unittest.TestCase):
    def test_gui_and_cli_expose_only_three_noise_models(self):
        project = Path(__file__).resolve().parents[1]
        gui_source = (project / "app.py").read_text(encoding="utf-8")
        cli_source = (project / "main.py").read_text(encoding="utf-8")
        self.assertNotIn('"Speckle": "speckle"', gui_source)
        self.assertNotIn('"Poisson": "poisson"', gui_source)
        self.assertNotIn('"Uniform": "uniform"', gui_source)
        self.assertNotIn('"speckle"', cli_source)
        self.assertNotIn('"poisson"', cli_source)
        self.assertNotIn('"uniform"', cli_source)

    def test_parameter_controls_do_not_reference_removed_models(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        for removed in ("speckle", "poisson", "uniform", "poisson_peaks", "amplitudes"):
            self.assertNotIn(removed, source.lower())
