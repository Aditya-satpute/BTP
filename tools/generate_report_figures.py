"""Generate clear, publication-style processing figures for the BTP report."""

from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.tube_analyzer import (  # noqa: E402
    _extract_signals,
    build_persistent_mask,
    tube_path,
    valid_path_mask,
)
from scipy.ndimage import median_filter  # noqa: E402


VIDEO = ROOT / "Videos" / "1-s2.0-S0735193325003240-mmc1.mp4"
OUTPUT = ROOT / "artifacts" / "report_figures"


def _put_centered(image: np.ndarray, text: str, y: int, scale: float, color: tuple[int, int, int], thickness: int = 1) -> None:
    size, _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, thickness)
    x = max(0, (image.shape[1] - size[0]) // 2)
    cv2.putText(image, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)


def _base_plot(data_bgr: np.ndarray, fps: float, title: str, subtitle: str) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    plot_w, plot_h = 1420, 650
    left, top, right, bottom = 145, 125, 95, 135
    canvas = np.full((top + plot_h + bottom, left + plot_w + right, 3), (255, 255, 255), dtype=np.uint8)
    rendered = cv2.resize(data_bgr, (plot_w, plot_h), interpolation=cv2.INTER_AREA)
    canvas[top : top + plot_h, left : left + plot_w] = rendered
    ink = (35, 42, 48)
    muted = (85, 92, 98)
    cv2.rectangle(canvas, (left, top), (left + plot_w, top + plot_h), ink, 2)
    cv2.putText(canvas, title, (left, 48), cv2.FONT_HERSHEY_SIMPLEX, 0.95, ink, 2, cv2.LINE_AA)
    cv2.putText(canvas, subtitle, (left, 88), cv2.FONT_HERSHEY_SIMPLEX, 0.52, muted, 1, cv2.LINE_AA)

    duration = data_bgr.shape[0] / fps
    for i in range(5):
        y = top + round(i * plot_h / 4)
        value = duration * i / 4
        cv2.line(canvas, (left - 8, y), (left, y), ink, 2)
        cv2.putText(canvas, f"{value:4.1f}", (50, y + 7), cv2.FONT_HERSHEY_SIMPLEX, 0.50, ink, 1, cv2.LINE_AA)
    label = np.full((34, 190, 3), 255, dtype=np.uint8)
    cv2.putText(label, "Elapsed time (s)", (4, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.52, ink, 1, cv2.LINE_AA)
    label = cv2.rotate(label, cv2.ROTATE_90_COUNTERCLOCKWISE)
    ly = top + (plot_h - label.shape[0]) // 2
    canvas[ly : ly + label.shape[0], 6 : 6 + label.shape[1]] = label

    ticks = [(0.0, "Left leg"), (0.5, "U-bend"), (1.0, "Right leg")]
    for fraction, label in ticks:
        x = left + round(fraction * plot_w)
        cv2.line(canvas, (x, top + plot_h), (x, top + plot_h + 8), ink, 2)
        size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
        cv2.putText(canvas, label, (x - size[0] // 2, top + plot_h + 38), cv2.FONT_HERSHEY_SIMPLEX, 0.48, ink, 1, cv2.LINE_AA)
    _put_centered(canvas, "Position along calibrated tube path", top + plot_h + 90, 0.58, ink, 1)
    return canvas, (left, top, plot_w, plot_h)


def build_figures() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    probe = cv2.VideoCapture(str(VIDEO))
    width = int(probe.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(probe.get(cv2.CAP_PROP_FRAME_HEIGHT))
    probe.release()
    path = tube_path(width, height)
    signals, _, fps, _, _ = _extract_signals(VIDEO, path)
    temporal_median = np.median(median_filter(signals, size=(3, 5)), axis=0)
    valid = valid_path_mask(path, temporal_median)
    persistent, score, _, threshold = build_persistent_mask(signals, valid)

    # Figure 2.2: robust normalized score rather than raw absolute differences.
    clipped = score.copy()
    clipped[:, ~valid] = np.nan
    finite = clipped[np.isfinite(clipped)]
    high = float(np.percentile(finite, 98.5)) if finite.size else 1.0
    normalized = np.clip(np.nan_to_num(clipped, nan=0.0), 0.0, max(high, 0.1))
    normalized = (normalized / max(high, 0.1) * 255).astype(np.uint8)
    colored = cv2.applyColorMap(normalized, cv2.COLORMAP_VIRIDIS)
    colored[:, ~valid] = (175, 175, 175)
    canvas, (left, top, plot_w, plot_h) = _base_plot(
        colored,
        fps,
        "Stage 2  Robust time-tube intensity-change map",
        "Each row is one video frame; values are normalized against the median intensity at the same tube position.",
    )
    # Horizontal color legend.
    bar_w, bar_h = 470, 22
    bar_x, bar_y = left + plot_w - bar_w, 63
    gradient = np.tile(np.arange(256, dtype=np.uint8), (bar_h, 1))
    gradient = cv2.resize(cv2.applyColorMap(gradient, cv2.COLORMAP_VIRIDIS), (bar_w, bar_h))
    canvas[bar_y : bar_y + bar_h, bar_x : bar_x + bar_w] = gradient
    cv2.rectangle(canvas, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h), (55, 55, 55), 1)
    cv2.putText(canvas, "Low change", (bar_x, bar_y - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (55, 55, 55), 1, cv2.LINE_AA)
    cv2.putText(canvas, "High change", (bar_x + bar_w - 94, bar_y - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (55, 55, 55), 1, cv2.LINE_AA)
    cv2.imwrite(str(OUTPUT / "figure_2_2_time_tube_map.png"), canvas, [cv2.IMWRITE_PNG_COMPRESSION, 3])

    # Figure 2.3: categorical mask with a fixed legend and no false color interpolation.
    categories = np.zeros((*persistent.shape, 3), dtype=np.uint8)
    categories[:] = (242, 244, 246)  # valid liquid/non-vapour region
    categories[persistent] = (178, 125, 24)  # teal in RGB after BGR conversion below
    categories[:, ~valid] = (155, 155, 155)
    # Use a clean dark teal for retained regions in BGR.
    categories[persistent] = (178, 128, 18)
    canvas2, (left2, top2, plot_w2, _) = _base_plot(
        categories,
        fps,
        "Stage 3  Persistent vapour-plug mask",
        f"Multi-frame regions retained at the video-level threshold ({threshold:.2f}); short flashes and hidden clamp zones are excluded.",
    )
    legend_y = 73
    legend_items = [
        ((178, 128, 18), "Retained vapour-plug region"),
        ((242, 244, 246), "Valid tube without detected vapour"),
        ((155, 155, 155), "Ignored clamp or occluded position"),
    ]
    x = left2 + plot_w2 - 880
    for color, label_text in legend_items:
        cv2.rectangle(canvas2, (x, legend_y - 15), (x + 25, legend_y + 5), color, -1)
        cv2.rectangle(canvas2, (x, legend_y - 15), (x + 25, legend_y + 5), (65, 65, 65), 1)
        cv2.putText(canvas2, label_text, (x + 34, legend_y + 2), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (55, 55, 55), 1, cv2.LINE_AA)
        x += 285
    # Nearest-neighbour redraw preserves categorical edges.
    clean = cv2.resize(categories, (plot_w2, 650), interpolation=cv2.INTER_NEAREST)
    canvas2[top2 : top2 + 650, left2 : left2 + plot_w2] = clean
    cv2.rectangle(canvas2, (left2, top2), (left2 + plot_w2, top2 + 650), (35, 42, 48), 2)
    cv2.imwrite(str(OUTPUT / "figure_2_3_persistence_mask.png"), canvas2, [cv2.IMWRITE_PNG_COMPRESSION, 3])

    print(OUTPUT / "figure_2_2_time_tube_map.png")
    print(OUTPUT / "figure_2_3_persistence_mask.png")


if __name__ == "__main__":
    build_figures()
