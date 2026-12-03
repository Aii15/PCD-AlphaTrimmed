"""RGB image loading and saving helpers."""
from __future__ import annotations
from pathlib import Path
import cv2
import numpy as np


def load_rgb(path: str | Path) -> np.ndarray:
    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None:
        raise FileNotFoundError(f"Image could not be read: {path}")
    return cv2.cvtColor(image, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0


def save_rgb(path: str | Path, image: np.ndarray) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    arr = np.asarray(image, dtype=np.float32)
    if arr.ndim != 3 or arr.shape[2] != 3:
        raise ValueError("Expected RGB image.")
    bgr = cv2.cvtColor(np.round(np.clip(arr, 0.0, 1.0) * 255).astype(np.uint8),
                       cv2.COLOR_RGB2BGR)
    if not cv2.imwrite(str(target), bgr):
        raise IOError(f"Could not save image: {target}")
