"""Create a synthetic RGB image for software demonstration only.

This is not a natural-image benchmark and should not be used as the sole
scientific dataset in the research article.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import cv2
import numpy as np


def create_demo_image(size: int = 256) -> np.ndarray:
    if size < 64:
        raise ValueError("Demo image size should be at least 64 pixels.")
    y, x = np.mgrid[0:size, 0:size]
    xx = x / (size - 1)
    yy = y / (size - 1)
    image = np.stack([
        0.15 + 0.75 * xx,
        0.10 + 0.70 * yy,
        0.25 + 0.45 * (1.0 - xx * yy),
    ], axis=2)
    image = np.clip(image, 0, 1)
    bgr = cv2.cvtColor(np.round(image * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
    cv2.rectangle(bgr, (size // 12, size // 8), (size // 3, size // 2), (40, 210, 245), -1)
    cv2.circle(bgr, (3 * size // 4, size // 3), size // 8, (220, 70, 40), -1)
    cv2.line(bgr, (size // 12, 3 * size // 4), (11 * size // 12, 3 * size // 4), (245, 245, 245), max(2, size // 80))
    for offset in range(-size // 5, size // 5, max(4, size // 32)):
        cv2.line(bgr, (size // 2 + offset, size // 2),
                 (size // 2 + offset + size // 7, 5 * size // 6),
                 (30, 30, 30), 1)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="dataset/demo_rgb.png")
    parser.add_argument("--size", type=int, default=256)
    args = parser.parse_args()
    image = create_demo_image(args.size)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    bgr = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    if not cv2.imwrite(str(out), bgr):
        raise IOError(f"Could not save image to {out}")
    print(f"Demo image saved: {out}")
    print("Note: use natural clean RGB reference images for research results.")


if __name__ == "__main__":
    main()
