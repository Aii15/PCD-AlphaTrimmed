"""Streamlit GUI for the Adaptive ATMF research project.

Run: streamlit run app.py
The GUI uses the same experiment engine as main.py; it does not duplicate
filter implementations.
"""
from __future__ import annotations

import re
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Iterable

import pandas as pd
import streamlit as st

from adaptive_atmf.experiment import run_experiment
from adaptive_atmf.image_io import load_rgb
from adaptive_atmf.actual_diagnostics import (
    generate_all_metric_figures, generate_condition_diagnostics, METRIC_LABELS,
    METRIC_FILE_LABELS,
)
from adaptive_atmf.filters.accelerated import NUMBA_AVAILABLE, warmup_acceleration

PROJECT_ROOT = Path(__file__).resolve().parent
OUTPUT_ROOT = PROJECT_ROOT / "outputs" / "gui_runs"

NOISE_LABELS = {
    "Gaussian": "gaussian",
    "Salt-and-Pepper": "salt_pepper",
    "Speckle": "speckle",
    "Poisson": "poisson",
    "Uniform": "uniform",
    "Mixed Gaussian + Salt-and-Pepper": "mixed",
}
FILTER_LABELS = {
    "Arithmetic Mean": "mean",
    "Median": "median",
    "Fixed Alpha-Trimmed Mean": "fixed_atmf",
    "Taguchi Adaptive (Filter II)": "taguchi",
    "Jaeckel Adaptive (Filter III)": "jaeckel",
    "Proposed Symmetry-Adaptive (Paper 2004)": "proposed",
}
FILTER_DESCRIPTIONS = {
    "mean": "Merata-ratakan seluruh sampel pada jendela; baseline smoothing linear.",
    "median": "Mengambil median order statistics; robust terhadap sebagian outlier.",
    "fixed_atmf": "Membuang k sampel terkecil dan k terbesar, kemudian merata-ratakan sisanya.",
    "taguchi": "Menentukan alpha dari aktivitas lokal dan varians noise.",
    "jaeckel": "Memilih alpha dengan meminimalkan estimasi varians asimtotik berbasis Winsorized variance.",
    "proposed": "Memperluas sampel pusat selama kriteria simetri diskret dengan threshold T terpenuhi.",
}

NOISE_DESCRIPTIONS = {
    "gaussian": (
        "Derau aditif dengan sampel berdistribusi normal dan rata-rata nol. "
        "Parameter sigma (σ) adalah simpangan baku; variansnya σ². "
        "Pada citra 8-bit/ternormalisasi, nilai akhir dipotong ke rentang [0, 1] (clipping)."
    ),
    "salt_pepper": (
        "Derau impulsif yang mengganti sebagian piksel secara acak menjadi hitam (0) atau putih (1). "
        "Parameter densitas (p) menyatakan proporsi total piksel yang diganti; masing-masing jenis "
        "impuls mendapat peluang sekitar p/2."
    ),
    "speckle": (
        "Derau multiplikatif: citra dikalikan dengan faktor gangguan acak, sehingga besarnya "
        "gangguan bergantung pada intensitas piksel. Parameter sigma mengatur simpangan baku "
        "komponen acaknya."
    ),
    "poisson": (
        "Derau pencacahan (shot noise) yang mengikuti distribusi Poisson. Parameter tingkat puncak "
        "menentukan skala hitungan; semakin kecil nilainya, semakin kuat derau relatifnya."
    ),
    "uniform": (
        "Derau aditif dengan nilai acak seragam pada interval −a sampai +a. Parameter amplitudo (a) "
        "menentukan batas gangguan; varians teoritisnya a²/3 sebelum clipping."
    ),
    "mixed": (
        "Kombinasi derau Gaussian aditif dan Salt-and-Pepper impulsif. Gaussian ditambahkan terlebih "
        "dahulu, lalu sebagian piksel diganti menjadi 0 atau 1. Dua parameter utamanya adalah sigma "
        "dan densitas impuls (p)."
    ),
}

NOISE_DISPLAY_LABELS = {
    "gaussian": "Gaussian",
    "salt_pepper": "Salt-and-Pepper",
    "speckle": "Speckle",
    "poisson": "Poisson",
    "uniform": "Uniform",
    "mixed": "Gaussian + Salt-and-Pepper (campuran)",
}

# Internal column names remain stable for reproducibility and programmatic use.
# GUI tables and user-facing CSV exports use readable Indonesian labels.
COLUMN_LABELS = {
    "image": "Nama citra",
    "noise_model": "Model gangguan",
    "sigma": "Simpangan baku derau (σ)",
    "density": "Densitas impuls (p)",
    "amplitude": "Amplitudo derau (a)",
    "poisson_peak": "Tingkat puncak Poisson",
    "window_size": "Ukuran jendela (piksel)",
    "repeat": "Pengulangan ke-",
    "seed": "Kunci pembangkit acak (seed)",
    "filter": "Algoritma",
    "runtime_seconds": "Waktu proses total (detik)",
    "filter_runtime_seconds": "Waktu filtering (detik)",
    "variance_estimation_seconds": "Waktu estimasi varians (detik)",
    "variance_mode": "Metode estimasi varians Taguchi",
    "taguchi_variance_R": "Estimasi varians kanal merah (R)",
    "taguchi_variance_G": "Estimasi varians kanal hijau (G)",
    "taguchi_variance_B": "Estimasi varians kanal biru (B)",
    "SNR_dB": "SNR (Pers. 16, dB)",
    "PSNR_dB": "PSNR (dB)",
    "SSIM": "SSIM (kemiripan struktur)",
    "MSE": "MSE (kuadrat galat rata-rata)",
    "MAE": "MAE (galat absolut rata-rata)",
}

METRIC_PRETTY = {
    "SNR_dB": "SNR (Pers. 16, dB)",
    "PSNR_dB": "PSNR (dB)",
    "SSIM": "SSIM (kemiripan struktur)",
    "MSE": "MSE (kuadrat galat rata-rata)",
    "MAE": "MAE (galat absolut rata-rata)",
    "runtime_seconds": "Waktu proses total (detik)",
    "filter_runtime_seconds": "Waktu filtering saja (detik)",
    "variance_estimation_seconds": "Waktu estimasi varians (detik)",
}

FILTER_DISPLAY_LABELS = {
    "mean": "Arithmetic Mean",
    "median": "Median",
    "fixed_atmf": "Fixed Alpha-Trimmed Mean",
    "taguchi": "Taguchi (Filter II)",
    "jaeckel": "Jaeckel (Filter III)",
    "proposed": "Proposed Adaptive ATMF",
}


def friendly_column_name(column: str) -> str:
    """Translate raw and flattened summary column names into readable labels."""
    if column in COLUMN_LABELS:
        return COLUMN_LABELS[column]
    for suffix, suffix_label in (("_mean", "Rata-rata"), ("_std", "Simpangan baku")):
        if column.endswith(suffix):
            base = column[:-len(suffix)]
            if base in METRIC_PRETTY:
                return f"{suffix_label} {METRIC_PRETTY[base]}"
            if base in COLUMN_LABELS:
                return f"{suffix_label} {COLUMN_LABELS[base]}"
    return column.replace("_", " ").strip().capitalize()


def make_friendly_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a display/export copy with readable headers and values."""
    shown = frame.copy()
    shown = shown.rename(columns={col: friendly_column_name(str(col)) for col in shown.columns})
    if "Algoritma" in shown.columns:
        shown["Algoritma"] = shown["Algoritma"].map(
            lambda value: FILTER_DISPLAY_LABELS.get(str(value), str(value))
        )
    if "Model gangguan" in shown.columns:
        shown["Model gangguan"] = shown["Model gangguan"].map(
            lambda value: NOISE_DISPLAY_LABELS.get(str(value), str(value))
        )
    if "Metode estimasi varians Taguchi" in shown.columns:
        shown["Metode estimasi varians Taguchi"] = shown["Metode estimasi varians Taguchi"].map(
            lambda value: {"estimated": "Estimasi robust MAD", "oracle": "Varians teoritis (oracle)"}.get(str(value), str(value))
        )
    return shown


def describe_condition_path(relative_path: Path) -> str:
    """Convert internal result-folder components to a human-readable label."""
    parts = relative_path.parts
    if len(parts) < 4:
        return str(relative_path).replace("_", " ")
    image_name, noise_key, parameter_key, window_key = parts[-4:]
    labels = []
    parameter_names = {
        "sigma": "Simpangan baku derau",
        "density": "Densitas impuls",
        "amplitude": "Amplitudo derau",
        "poisson_peak": "Tingkat puncak Poisson",
    }
    for match in re.finditer(r"([A-Za-z_]+)-([-+]?(?:\d+(?:\.\d*)?|\.\d+))", parameter_key):
        key, value = match.group(1), match.group(2)
        labels.append(f"{parameter_names.get(key, key.replace('_', ' '))}: {value}")
    window_match = re.search(r"window_(\d+)", window_key)
    window_label = f"Jendela {window_match.group(1)}×{window_match.group(1)}" if window_match else window_key
    noise_label = NOISE_DISPLAY_LABELS.get(noise_key, noise_key.replace("_", " "))
    detail = " · ".join(labels) if labels else parameter_key.replace("_", " ")
    return f"{image_name} · {noise_label} · {detail} · {window_label}"


def parse_float_list(raw: str, label: str) -> list[float]:
    tokens = [x for x in re.split(r"[,;\s]+", raw.strip()) if x]
    if not tokens:
        raise ValueError(f"{label}: minimal masukkan satu nilai.")
    try:
        values = [float(x) for x in tokens]
    except ValueError as exc:
        raise ValueError(f"{label}: format angka tidak valid.") from exc
    if any(x < 0 for x in values):
        raise ValueError(f"{label}: nilai tidak boleh negatif.")
    return values


def safe_stem(filename: str) -> str:
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(filename).stem).strip("_.")
    return value or "image"


def save_uploaded_images(files: Iterable, destination: Path) -> list[str]:
    destination.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, item in enumerate(files, start=1):
        suffix = Path(item.name).suffix.lower() or ".png"
        path = destination / f"{i:02d}_{safe_stem(item.name)}{suffix}"
        path.write_bytes(item.getvalue())
        # Validate that the uploaded file can be decoded by the project's loader.
        load_rgb(path)
        paths.append(str(path))
    return paths


def make_zip(folder: Path, zip_path: Path) -> Path:
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in folder.rglob("*"):
            if path.is_file() and path != zip_path:
                archive.write(path, path.relative_to(folder))
    return zip_path


def noise_controls(noise_label: str, mode: str) -> dict:
    """Show parameter controls and return lists expected by run_experiment."""
    noise = NOISE_LABELS[noise_label]
    sweep = mode == "Eksperimen bertingkat"
    params = {
        "sigmas": [0.05],
        "densities": [0.10],
        "amplitudes": [0.05],
        "poisson_peaks": [30.0],
    }

    if noise in ("gaussian", "speckle", "mixed"):
        if sweep:
            params["sigmas"] = parse_float_list(
                st.text_input("Daftar simpangan baku derau (sigma)", "0.02, 0.05, 0.10, 0.15"), "Sigma"
            )
        else:
            params["sigmas"] = [float(st.slider(
                "Simpangan baku derau (sigma)", 0.0, 0.30, 0.05, 0.01,
                help="Mengatur besar simpangan baku gangguan Gaussian atau Speckle. Nilai lebih besar umumnya menghasilkan gangguan lebih kuat."
            ))]

    if noise in ("salt_pepper", "mixed"):
        if sweep:
            params["densities"] = parse_float_list(
                st.text_input("Daftar densitas piksel impuls (p)", "0.05, 0.10, 0.20, 0.30"), "Densitas impuls"
            )
        else:
            params["densities"] = [float(st.slider(
                "Densitas piksel impuls (p)", 0.0, 0.50, 0.10, 0.01,
                help="Proporsi piksel yang diganti menjadi hitam atau putih. Densitas 0,10 berarti sekitar 10% piksel terkena impuls."
            ))]

    if noise == "uniform":
        if sweep:
            params["amplitudes"] = parse_float_list(
                st.text_input("Daftar amplitudo derau Uniform (a)", "0.02, 0.05, 0.10, 0.15"), "Amplitudo"
            )
        else:
            params["amplitudes"] = [float(st.slider(
                "Amplitudo derau Uniform (a)", 0.0, 0.30, 0.05, 0.01,
                help="Batas atas dan bawah gangguan seragam U(−a, +a). Amplitudo lebih besar berarti rentang gangguan lebih lebar."
            ))]

    if noise == "poisson":
        if sweep:
            params["poisson_peaks"] = parse_float_list(
                st.text_input("Daftar tingkat puncak Poisson", "10, 20, 40, 80"), "Tingkat puncak Poisson"
            )
        else:
            params["poisson_peaks"] = [float(st.number_input(
                "Tingkat puncak Poisson", min_value=1.0, max_value=1000.0,
                value=30.0, step=1.0,
                help="Skala tingkat pencacahan untuk membangkitkan shot noise. Nilai lebih kecil menghasilkan derau relatif lebih kuat."
            ))]

    if any(x > 1 for x in params["densities"]):
        raise ValueError("Densitas impuls harus berada pada rentang 0 sampai 1.")
    if any(x <= 0 for x in params["poisson_peaks"]):
        raise ValueError("Semua tingkat puncak Poisson harus lebih besar dari 0.")
    return params


def render_result(run_dir: Path) -> None:
    result_dir = run_dir / "results"
    raw_file = result_dir / "metrics_raw.csv"
    summary_file = result_dir / "metrics_summary.csv"
    if not raw_file.exists() or not summary_file.exists():
        st.warning("File hasil eksperimen tidak ditemukan.")
        return

    raw = pd.read_csv(raw_file)
    summary = pd.read_csv(summary_file)

    st.header("Hasil eksperimen")
    available_metrics = [key for key in METRIC_LABELS if key in raw.columns]
    if not available_metrics:
        st.error("Tidak ada kolom metrik yang dapat divisualisasikan pada metrics_raw.csv.")
        return

    # Tampilkan ringkasan seluruh metrik sekaligus. Metrik dengan satuan
    # berbeda tidak digabung ke satu sumbu grafik agar tidak menyesatkan.
    summary_by_filter = raw.groupby("filter", dropna=False)[available_metrics].agg(["mean", "std"])
    summary_by_filter.columns = [f"{metric}_{stat}" for metric, stat in summary_by_filter.columns]
    summary_by_filter = summary_by_filter.reset_index()
    summary_by_filter_display = make_friendly_table(summary_by_filter)
    raw_display = make_friendly_table(raw)
    summary_display = make_friendly_table(summary)

    # Persist readable copies for spreadsheet users while retaining the raw
    # machine-readable CSVs for reproducibility and downstream processing.
    friendly_full_path = result_dir / "hasil_eksperimen_lengkap.csv"
    friendly_summary_path = result_dir / "ringkasan_performa_algoritma.csv"
    raw_display.to_csv(friendly_full_path, index=False, encoding="utf-8-sig")
    summary_display.to_csv(friendly_summary_path, index=False, encoding="utf-8-sig")

    col1, col2, col3 = st.columns(3)
    if "PSNR_dB" in raw:
        col1.metric("Rata-rata PSNR", f"{raw['PSNR_dB'].mean():.3f} dB")
    if "SSIM" in raw:
        col2.metric("Rata-rata SSIM", f"{raw['SSIM'].mean():.4f}")
    col3.metric("Jumlah observasi", f"{len(raw):,}")

    st.subheader("Ringkasan performa setiap algoritma")
    st.dataframe(summary_by_filter_display, use_container_width=True, hide_index=True)
    st.caption(
        "Tabel menampilkan mean dan standar deviasi seluruh metrik. Jika eksperimen "
        "memuat beberapa tingkat noise atau ukuran jendela, gunakan diagram performa "
        "di bawah untuk membaca pengaruh parameter secara terpisah; rerata gabungan "
        "ini hanya ringkasan deskriptif. Rata-rata adalah mean antar pengulangan; simpangan baku "
        "menunjukkan variasinya. SNR memakai definisi Persamaan (16) paper, sedangkan PSNR "
        "adalah metrik yang berbeda. SSIM mengukur kemiripan struktur; MSE dan MAE mengukur galat."
    )
    with st.expander("Data metrik seluruh pengulangan"):
        st.dataframe(raw_display, use_container_width=True, hide_index=True)
    with st.expander("Ringkasan per kondisi (mean dan standar deviasi)"):
        st.dataframe(summary_display, use_container_width=True, hide_index=True)

    st.subheader("Perbandingan citra: asli, noisy, dan hasil restorasi")
    comparisons = sorted(result_dir.rglob("comparison.png"))
    if comparisons:
        options = {describe_condition_path(p.parent.relative_to(result_dir)): p for p in comparisons}
        selected = st.selectbox("Pilih kondisi eksperimen", list(options))
        comparison_path = options[selected]
        condition_folder = comparison_path.parent
        original_path = condition_folder / "original.png"
        noisy_path = condition_folder / "noisy.png"
        filter_files = {p.stem: p for p in sorted(condition_folder.glob("*.png"))
                        if p.stem in set(FILTER_LABELS.values())}
        if original_path.exists() and noisy_path.exists() and filter_files:
            chosen_filter = st.selectbox(
                "Pilih hasil algoritma untuk dibandingkan",
                list(filter_files),
                format_func=lambda value: FILTER_DISPLAY_LABELS.get(value, value),
                key="chosen_filter_view",
            )
            c1, c2, c3 = st.columns(3)
            c1.image(str(original_path), caption="Citra asli", use_container_width=True)
            c2.image(str(noisy_path), caption="Citra terkena noise", use_container_width=True)
            c3.image(
                str(filter_files[chosen_filter]),
                caption=f"Hasil restorasi: {FILTER_DISPLAY_LABELS.get(chosen_filter, chosen_filter)}",
                use_container_width=True,
            )
        st.image(str(comparison_path), caption=f"Montase seluruh hasil — {selected}",
                 use_container_width=True)

        histogram_path = condition_folder / "color_luminance_histogram.png"
        if histogram_path.exists():
            with st.expander("Histogram luminansi citra RGB aktual", expanded=False):
                st.image(str(histogram_path), use_container_width=True)

        st.subheader("Diagram citra aktual untuk kondisi terpilih")
        try:
            selected_method_names = list(filter_files.keys())
            actual_diagram_paths = generate_condition_diagnostics(
                condition_folder, selected_filters=selected_method_names,
                max_surface_side=48, force=False,
            )
            diag_tabs = st.tabs(["Permukaan 3-D + histogram", "Histogram intensitas", "Histogram residual"])
            with diag_tabs[0]:
                st.image(str(actual_diagram_paths["surface"]), use_container_width=True)
                st.caption("Permukaan memakai luminansi (kombinasi R, G, B) dari piksel citra original, noisy, dan hasil filter pada kondisi yang benar-benar dipilih. Permukaan di-downsample hanya untuk visualisasi.")
            with diag_tabs[1]:
                st.image(str(actual_diagram_paths["histogram"]), use_container_width=True)
            with diag_tabs[2]:
                st.image(str(actual_diagram_paths["residual"]), use_container_width=True)
                st.caption("Residual Noisy − Original merepresentasikan gangguan aktual; residual hasil filter − Original merepresentasikan error restorasi terhadap referensi bersih.")
        except Exception as exc:
            st.warning(f"Diagram citra aktual tidak dapat dibuat: {exc}")

        with st.expander("Lihat semua citra hasil dan peta alpha per algoritma"):
            image_files = list(filter_files.values())
            alpha_files = sorted(condition_folder.glob("*_alpha_map.png"))
            if image_files:
                cols = st.columns(min(3, len(image_files)))
                for index, image_path in enumerate(image_files):
                    with cols[index % len(cols)]:
                        st.image(str(image_path), caption=FILTER_DISPLAY_LABELS.get(image_path.stem, image_path.stem.replace("_", " ")), use_container_width=True)
            if alpha_files:
                st.markdown("**Peta alpha**")
                cols = st.columns(min(3, len(alpha_files)))
                for index, image_path in enumerate(alpha_files):
                    with cols[index % len(cols)]:
                        method_name = image_path.stem.removesuffix("_alpha_map")
                        friendly_method = FILTER_DISPLAY_LABELS.get(method_name, method_name.replace("_", " "))
                        st.image(
                            str(image_path),
                            caption=f"Peta alpha — {friendly_method}",
                            use_container_width=True,
                        )

    st.subheader("Diagram performa dari data eksperimen aktual")
    actual_plot_dir = result_dir / "actual_diagnostics"
    actual_plots = sorted(actual_plot_dir.glob("*.png")) if actual_plot_dir.exists() else []
    if actual_plots:
        # Semua metrik ditampilkan sekaligus; tidak ada dropdown pemilih diagram.
        # Satu metrik dapat memiliki beberapa gambar jika ada banyak citra/jendela.
        shown_plot_paths: set[Path] = set()
        for metric_key, metric_label in METRIC_LABELS.items():
            metric_token = METRIC_FILE_LABELS.get(metric_key, metric_key)
            metric_plots = sorted(
                p for p in actual_plots
                if p.stem.endswith(f"_{metric_token}") or p.stem.endswith(f"_{metric_key}")
            )
            if not metric_plots:
                continue
            st.markdown(f"#### {metric_label}")
            if len(metric_plots) == 1:
                st.image(
                    str(metric_plots[0]),
                    caption=f"{metric_label} — hasil pengukuran aktual pada kondisi eksperimen",
                    use_container_width=True,
                )
            else:
                cols = st.columns(2)
                for index, plot_path in enumerate(metric_plots):
                    with cols[index % 2]:
                        st.image(
                            str(plot_path),
                            caption=f"{metric_label} — diagram {index + 1} dari kondisi eksperimen aktual",
                            use_container_width=True,
                        )
            shown_plot_paths.update(metric_plots)

        # Backward-compatible display for figures from older runs whose names
        # do not end in a known metric key.
        other_plots = [p for p in actual_plots if p not in shown_plot_paths]
        if other_plots:
            st.markdown("#### Diagram tambahan")
            cols = st.columns(2)
            for index, plot_path in enumerate(other_plots):
                with cols[index % 2]:
                    st.image(str(plot_path), caption="Diagram tambahan dari pengukuran aktual",
                             use_container_width=True)
        st.caption(
            "Seluruh diagram di atas dihitung dari metrics_raw.csv pada eksperimen ini. "
            "Setiap titik/sel berasal dari kondisi dan pengulangan yang benar-benar dijalankan. "
            "Untuk mixed noise, jika sigma dan densitas sama-sama bervariasi, diagram berupa "
            "heatmap sigma × densitas. SNR mengikuti Eq. (16), berbeda dari PSNR."
        )
    else:
        st.info("Diagram metrik aktual belum dibuat. Aktifkan pembuatan diagram saat menjalankan eksperimen.")

    st.subheader("Unduh hasil")
    c1, c2 = st.columns(2)
    c1.download_button(
        "Unduh data lengkap (nama kolom jelas)",
        friendly_full_path.read_bytes(),
        file_name="hasil_eksperimen_lengkap.csv", mime="text/csv",
    )
    c2.download_button(
        "Unduh ringkasan performa (nama kolom jelas)",
        friendly_summary_path.read_bytes(),
        file_name="ringkasan_performa_algoritma.csv", mime="text/csv",
    )
    with st.expander("Unduh CSV teknis (nama kolom internal)"):
        st.caption("File ini mempertahankan nama kolom internal untuk pemrosesan lanjutan dan audit. Untuk dibaca langsung di spreadsheet, gunakan dua unduhan berbahasa Indonesia di atas.")
        tech1, tech2 = st.columns(2)
        tech1.download_button("Unduh data mentah teknis", raw_file.read_bytes(),
                              file_name="metrics_raw_technical.csv", mime="text/csv")
        tech2.download_button("Unduh ringkasan teknis", summary_file.read_bytes(),
                              file_name="metrics_summary_technical.csv", mime="text/csv")
    zip_path = run_dir.parent / f"{run_dir.name}.zip"
    if not zip_path.exists():
        make_zip(run_dir, zip_path)
    st.download_button("Unduh seluruh hasil (.zip)", zip_path.read_bytes(),
                       file_name=zip_path.name, mime="application/zip", type="primary")
    st.caption(f"Folder penyimpanan hasil eksperimen: {run_dir}")


def main() -> None:
    st.set_page_config(
        page_title="Adaptive ATMF Research Lab",
        page_icon="🖼️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.title("Adaptive Alpha-Trimmed Mean Filter — Research Lab")
    st.write("Eksperimen reduksi derau pada citra RGB dengan beberapa algoritma pembanding dan model gangguan.")
    if NUMBA_AVAILABLE:
        st.success("Backend Numba tersedia untuk Proposed Filter pada citra besar. Mean, Median, Fixed ATMF, Taguchi, dan Jaeckel memakai jalur NumPy yang terukur lebih efisien untuk operasi vektornya.")
    else:
        st.warning("Numba tidak tersedia. Program memakai backend NumPy yang lebih lambat. Instal dengan: pip install numba")
    st.info(
        "Unggah citra bersih sebagai referensi. Aplikasi akan membangkitkan noise sintetis, "
        "menjalankan filter pada realisasi noise yang sama, menghitung metrik, dan menyimpan hasil. "
        "Metrik MSE/PSNR/SSIM hanya bermakna sebagai evaluasi terukur karena citra referensi bersih tersedia."
    )

    with st.sidebar:
        st.header("1. Input citra")
        uploads = st.file_uploader(
            "Pilih satu atau beberapa citra RGB bersih",
            type=["png", "jpg", "jpeg", "bmp", "tif", "tiff"],
            accept_multiple_files=True,
            help="Gunakan citra bersih, bukan citra yang sudah diberi noise.",
        )
        st.divider()
        st.header("2. Model gangguan")
        noise_label = st.selectbox("Jenis gangguan (noise)", list(NOISE_LABELS))
        with st.expander(f"Penjelasan: {noise_label}", expanded=False):
            st.caption(NOISE_DESCRIPTIONS[NOISE_LABELS[noise_label]])
        experiment_mode = st.radio("Mode eksperimen", ["Satu tingkat", "Eksperimen bertingkat"],
                                    help="Bertingkat menguji beberapa tingkat intensitas noise dalam satu proses.")
        try:
            noise_params = noise_controls(noise_label, experiment_mode)
        except ValueError as exc:
            st.error(str(exc))
            noise_params = None

        st.divider()
        st.header("3. Algoritma")
        selected_labels = st.multiselect(
            "Pilih algoritma",
            list(FILTER_LABELS),
            default=["Arithmetic Mean", "Median", "Fixed Alpha-Trimmed Mean",
                     "Taguchi Adaptive (Filter II)", "Jaeckel Adaptive (Filter III)",
                     "Proposed Symmetry-Adaptive (Paper 2004)"],
        )
        selected_filters = [FILTER_LABELS[x] for x in selected_labels]
        for label in selected_labels:
            with st.expander(label):
                st.caption(FILTER_DESCRIPTIONS[FILTER_LABELS[label]])

        st.divider()
        st.header("4. Parameter filter")
        st.caption("Parameter yang tampil mengikuti algoritma yang dipilih. Buka bagian penjelasan pada setiap pengaturan untuk membaca fungsi dan pengaruh parameternya.")

        window_sizes = st.multiselect(
            "Ukuran jendela", [3, 5, 7, 9], default=[5],
        )
        with st.expander("Penjelasan: ukuran jendela", expanded=False):
            st.caption(
                "Jendela persegi N×N yang digeser pada citra untuk mengambil sampel lokal. "
                "Ukuran harus ganjil agar mempunyai satu piksel pusat. Jendela lebih besar "
                "menggunakan lebih banyak sampel, tetapi dapat mengaburkan detail dan tepi."
            )

        # Keep defaults available for the experiment engine, but only show
        # algorithm-specific controls when the corresponding method is selected.
        alpha = 0.20
        if "fixed_atmf" in selected_filters:
            alpha = st.slider("Alpha untuk Fixed ATMF", 0.0, 0.49, 0.20, 0.01)
            with st.expander("Penjelasan: alpha Fixed ATMF", expanded=False):
                st.caption(
                    "Alpha menentukan proporsi sampel yang dibuang dari masing-masing ujung "
                    "setelah sampel diurutkan. Banyak sampel yang dibuang pada setiap sisi "
                    "adalah k = floor(alpha × n). Alpha 0 menghasilkan mean; alpha yang "
                    "mendekati 0,5 menghasilkan estimasi yang mendekati median."
                )

        threshold = 0.5
        if "proposed" in selected_filters:
            threshold = st.number_input(
                "Ambang simetri T untuk Proposed", min_value=0.0,
                max_value=5.0, value=0.5, step=0.05,
            )
            with st.expander("Penjelasan: threshold T Proposed", expanded=False):
                st.caption(
                    "T adalah toleransi terhadap perubahan rata-rata sampel pusat yang "
                    "digunakan dalam kriteria simetri diskret. Algoritma memperluas sampel "
                    "pusat selama perubahan terukur masih memenuhi ambang T. Nilai T=0,5 "
                    "digunakan pada eksperimen paper acuan."
                )

        jaeckel_min, jaeckel_max = 0.15, 0.45
        if "jaeckel" in selected_filters:
            jaeckel_min = st.number_input(
                "Batas bawah alpha Jaeckel", min_value=0.0,
                max_value=0.49, value=0.15, step=0.01,
            )
            jaeckel_max = st.number_input(
                "Batas atas alpha Jaeckel", min_value=0.01,
                max_value=0.49, value=0.45, step=0.01,
            )
            with st.expander("Penjelasan: rentang alpha Jaeckel", expanded=False):
                st.caption(
                    "Jaeckel mengevaluasi kandidat alpha diskret dalam rentang ini, lalu "
                    "memilih kandidat dengan estimasi varians asimtotik Winsorized terkecil. "
                    "Batas bawah harus lebih kecil daripada batas atas. Paper menggunakan "
                    "rentang praktis yang dibatasi sampai sekitar 0,45 pada eksperimennya."
                )

        variance_mode = "estimated"
        mad_windows = 500
        if "taguchi" in selected_filters:
            variance_mode = st.selectbox(
                "Estimasi varians derau untuk Taguchi",
                ["estimated", "oracle"], index=0,
                format_func=lambda x: "Estimasi robust MAD (lebih realistis)" if x == "estimated"
                else "Varians teoritis (oracle, pembanding ideal)",
            )
            with st.expander("Penjelasan: metode estimasi varians Taguchi", expanded=False):
                st.caption(
                    "Varians derau diperlukan untuk menghitung aktivitas lokal Taguchi. "
                    "Estimasi robust MAD memperkirakan skala derau dari citra noisy. "
                    "Mode oracle memakai varians teoritis dari generator derau sintetis "
                    "yang diketahui; hasilnya harus dilaporkan terpisah karena bukan "
                    "skenario blind denoising."
                )
            mad_windows = st.number_input(
                "Jumlah jendela sampel untuk MAD", min_value=50,
                max_value=10000, value=500, step=50,
                disabled=(variance_mode != "estimated"),
            )
            with st.expander("Penjelasan: jumlah sampel MAD", expanded=False):
                st.caption(
                    "Menentukan banyak lokasi jendela yang diambil untuk memperkirakan "
                    "varians secara robust menggunakan median absolute deviation. Lebih "
                    "banyak sampel dapat menstabilkan estimasi, tetapi menambah waktu "
                    "pra-pemrosesan. Pengaturan ini hanya aktif pada mode estimasi MAD."
                )

        repeats = st.number_input(
            "Jumlah pengulangan derau independen", min_value=1,
            max_value=30, value=3, step=1,
        )
        with st.expander("Penjelasan: jumlah pengulangan", expanded=False):
            st.caption(
                "Setiap pengulangan membangkitkan realisasi derau baru. Rata-rata dan "
                "simpangan baku metrik dihitung dari seluruh pengulangan. Menambah jumlah "
                "pengulangan dapat membuat ringkasan statistik lebih stabil, tetapi "
                "memperpanjang waktu eksperimen."
            )

        seed = st.number_input(
            "Seed pembangkit derau", min_value=0, max_value=2**31-1,
            value=2026, step=1,
        )
        with st.expander("Penjelasan: seed pembangkit derau", expanded=False):
            st.caption(
                "Seed mengendalikan pembangkit bilangan acak agar realisasi derau dapat "
                "direproduksi. Gunakan seed dan konfigurasi yang sama ketika mengulang "
                "eksperimen untuk memperoleh kondisi acak yang identik."
            )

        batch_rows = st.select_slider(
            "Jumlah baris pemrosesan per kelompok",
            options=[8, 16, 32, 64, 128], value=32,
        )
        with st.expander("Penjelasan: ukuran kelompok pemrosesan", expanded=False):
            st.caption(
                "Mengatur banyak baris citra yang diproses sekaligus pada backend NumPy. "
                "Pengaturan ini terutama berpengaruh ketika backend NumPy digunakan "
                "sebagai fallback tanpa Numba. Nilainya memengaruhi penggunaan memori "
                "dan kecepatan, bukan definisi matematis filter."
            )
        st.divider()
        st.header("5. Diagram dari hasil aktual")
        include_actual_diagrams = st.checkbox(
            "Buat diagram berdasarkan hasil eksperimen ini", value=True,
            help="Grafik metrik diambil dari metrics_raw.csv. Histogram dan permukaan 3-D menggunakan file original, noisy, dan output filter pada kondisi yang dipilih. Tidak ada simulasi noise tambahan."
        )
        st.caption(
            "Jika diaktifkan, GUI membuat dan menampilkan semua diagram metrik yang tersedia: "
            "SNR, PSNR, SSIM, MSE, MAE, dan runtime."
        )

    st.header("Konfigurasi eksperimen")
    if noise_params is not None:
        conditions_count = 1
        noise = NOISE_LABELS[noise_label]
        if noise in ("gaussian", "speckle"):
            conditions_count = len(noise_params["sigmas"])
        elif noise == "salt_pepper":
            conditions_count = len(noise_params["densities"])
        elif noise == "uniform":
            conditions_count = len(noise_params["amplitudes"])
        elif noise == "poisson":
            conditions_count = len(noise_params["poisson_peaks"])
        elif noise == "mixed":
            conditions_count = len(noise_params["sigmas"]) * len(noise_params["densities"])
        total_runs = (len(uploads or []) * conditions_count * len(window_sizes)
                      * int(repeats) * len(selected_filters))
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Jumlah citra", len(uploads or []))
        c2.metric("Kondisi noise", conditions_count)
        c3.metric("Algoritma dipilih", len(selected_filters))
        c4.metric("Jumlah proses filter", f"{total_runs:,}")
        if include_actual_diagrams:
            st.caption("Diagram tambahan akan dibuat untuk seluruh metrik yang tersedia berdasarkan hasil aktual pada run ini.")

    run_clicked = st.button("Jalankan eksperimen", type="primary", use_container_width=True,
                            disabled=(not uploads or not selected_filters or not window_sizes
                                      or noise_params is None or jaeckel_min >= jaeckel_max))
    if run_clicked:
        st.session_state.pop("last_run_dir", None)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        run_dir = OUTPUT_ROOT / f"run_{timestamp}"
        input_dir = run_dir / "input_images"
        results_dir = run_dir / "results"
        try:
            with st.spinner("Memvalidasi citra dan menyiapkan eksperimen..."):
                image_paths = save_uploaded_images(uploads, input_dir)
            needs_jit = False
            if NUMBA_AVAILABLE and "proposed" in selected_filters:
                for image_path in image_paths:
                    height, width = load_rgb(image_path).shape[:2]
                    if height * width >= 262_144:
                        needs_jit = True
                        break
            if needs_jit:
                with st.spinner("Menyiapkan Proposed Filter terakselerasi (kompilasi awal hanya pada pemakaian pertama)..."):
                    warmup_acceleration()

            progress_bar = st.progress(0.0, text="Memulai eksperimen")
            progress_text = st.empty()

            def update_main_progress(done: int, total: int, message: str) -> None:
                fraction = 0.0 if total <= 0 else done / total
                progress_bar.progress(min(max(fraction, 0.0), 1.0),
                                      text=f"Pemrosesan utama: {done}/{total}")
                progress_text.caption(message)

            raw, summary = run_experiment(
                image_paths=image_paths,
                noise=NOISE_LABELS[noise_label],
                output_dir=str(results_dir),
                filters=selected_filters,
                window_sizes=[int(x) for x in window_sizes],
                repeats=int(repeats),
                sigmas=noise_params["sigmas"],
                densities=noise_params["densities"],
                amplitudes=noise_params["amplitudes"],
                poisson_peaks=noise_params["poisson_peaks"],
                alpha=float(alpha),
                threshold=float(threshold),
                jaeckel_alpha_min=float(jaeckel_min),
                jaeckel_alpha_max=float(jaeckel_max),
                variance_mode=variance_mode,
                mad_windows=int(mad_windows),
                batch_rows=int(batch_rows),
                seed=int(seed),
                progress_callback=update_main_progress,
            )

            if include_actual_diagrams:
                with st.spinner("Membuat seluruh diagram metrik dari eksperimen aktual..."):
                    generate_all_metric_figures(
                        results_dir / "metrics_raw.csv",
                        results_dir / "actual_diagnostics",
                        noise_model=NOISE_LABELS[noise_label],
                    )

            st.session_state["last_run_dir"] = str(run_dir)
            st.success(f"Eksperimen selesai. {len(raw)} observasi utama tercatat.")
        except Exception as exc:  # Show actionable UI error rather than a silent failure.
            st.exception(exc)

    last_run = st.session_state.get("last_run_dir")
    if last_run and Path(last_run).exists():
        st.divider()
        render_result(Path(last_run))
    else:
        st.subheader("Sebelum menjalankan eksperimen")
        st.markdown(
            "1. Unggah citra bersih.\n"
            "2. Pilih jenis gangguan dan tingkat intensitas.\n"
            "3. Pilih algoritma dan ukuran jendela.\n"
            "4. Jalankan eksperimen, lalu telaah metrik, citra restorasi, peta alpha, dan diagram aktual."
        )
        st.warning("Hasil terbaik tidak ditentukan sebelumnya. Aplikasi menyajikan metrik agar kinerja setiap metode dapat dianalisis.")

    with st.expander("Landasan rumus utama", expanded=False):
        st.markdown("**Alpha-Trimmed Mean** — setelah sampel diurutkan, k nilai pada setiap ujung dibuang.")
        st.latex(r"ATMF = \frac{1}{n-2k}\sum_{i=k+1}^{n-k}x_{(i)},\quad k=\lfloor\alpha n\rfloor")
        st.markdown("**Proposed symmetry-adaptive filter** — membandingkan rata-rata sampel pusat yang berurutan.")
        st.latex(r"A_i=\frac{1}{2i+1}\sum_{j=N-i}^{N+i}x_{(j)},\quad D_i=n|A_i-A_{i-1}|\leq T")
        st.markdown("**Catatan warna:** algoritma skalar diterapkan secara independen pada kanal R, G, dan B. Ini adalah ekstensi channel-wise, bukan vector ordering.")


if __name__ == "__main__":
    main()
