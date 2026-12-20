"""Compare spatiotemporal tube-mask parameters before changing production code."""

from pathlib import Path
import sys

import cv2
import numpy as np
from scipy.ndimage import (
    binary_closing,
    binary_opening,
    gaussian_filter,
    label,
    median_filter,
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.tube_analyzer import _extract_signals, find_runs, tube_path, valid_path_mask


def persistent_mask(signals: np.ndarray, valid: np.ndarray, threshold: float) -> np.ndarray:
    signals = median_filter(signals, size=(3, 5))
    baseline = np.median(signals, axis=0)
    absolute = np.abs(signals - baseline)
    mad = np.median(absolute, axis=0)
    score = gaussian_filter(absolute / (1.4826 * mad[None, :] + 3.0), sigma=(1.2, 1.8))
    mask = (score >= threshold) & (absolute >= 4.0) & valid[None, :]
    mask = binary_closing(mask, structure=np.ones((7, 17), dtype=bool))
    mask = binary_opening(mask, structure=np.ones((3, 3), dtype=bool))
    components, total = label(mask)
    kept = np.zeros_like(mask)
    for component_id in range(1, total + 1):
        ys, xs = np.where(components == component_id)
        if len(ys) >= 35 and len(np.unique(ys)) >= 5 and xs.max() - xs.min() >= 4:
            kept[ys, xs] = True
    return kept


def persistent_quantile_mask(signals: np.ndarray, valid: np.ndarray, quantile: float) -> np.ndarray:
    signals = median_filter(signals, size=(3, 5))
    baseline = np.median(signals, axis=0)
    absolute = np.abs(signals - baseline)
    mad = np.median(absolute, axis=0)
    score = gaussian_filter(absolute / (1.4826 * mad[None, :] + 3.0), sigma=(1.2, 1.8))
    threshold = np.percentile(score[:, valid], quantile)
    mask = (score >= threshold) & (absolute >= 4.0) & valid[None, :]
    mask = binary_closing(mask, structure=np.ones((7, 17), dtype=bool))
    mask = binary_opening(mask, structure=np.ones((3, 3), dtype=bool))
    components, total = label(mask)
    kept = np.zeros_like(mask)
    for component_id in range(1, total + 1):
        ys, xs = np.where(components == component_id)
        if len(ys) >= 35 and len(np.unique(ys)) >= 5 and xs.max() - xs.min() >= 4:
            kept[ys, xs] = True
    return kept


def main() -> None:
    out_dir = ROOT / "artifacts" / "debug"
    out_dir.mkdir(parents=True, exist_ok=True)
    for video in sorted((ROOT / "Videos").glob("*.mp4")):
        cap = cv2.VideoCapture(str(video))
        width, height = int(cap.get(3)), int(cap.get(4))
        cap.release()
        path = tube_path(width, height)
        signals, *_ = _extract_signals(video, path)
        baseline = np.median(signals, axis=0)
        valid = valid_path_mask(path, baseline)
        print(video.name)
        for threshold in (0.75, 0.9, 1.05, 1.2, 1.4):
            mask = persistent_mask(signals, valid, threshold)
            counts = np.array([len(find_runs(row)) for row in mask])
            jumps = np.abs(np.diff(counts))
            print(
                threshold,
                "median", np.median(counts),
                "p90", np.percentile(counts, 90),
                "max", counts.max(),
                "mean_jump", round(float(np.mean(jumps)), 2),
                "big_jumps", int(np.sum(jumps >= 3)),
            )
        for quantile in (75, 80, 82, 85, 88, 90):
            mask = persistent_quantile_mask(signals, valid, quantile)
            counts = np.array([len(find_runs(row)) for row in mask])
            jumps = np.abs(np.diff(counts))
            print(
                "q", quantile, "median", np.median(counts), "p90", np.percentile(counts, 90),
                "max", counts.max(), "mean_jump", round(float(np.mean(jumps)), 2),
                "big_jumps", int(np.sum(jumps >= 3)),
            )
        mask = persistent_mask(signals, valid, 1.05)
        image = (mask.T.astype(np.uint8) * 255)
        image = cv2.resize(image, (image.shape[1] * 2, image.shape[0]), interpolation=cv2.INTER_NEAREST)
        cv2.imwrite(str(out_dir / f"{video.stem}_persistent_mask.png"), image)


if __name__ == "__main__":
    main()
