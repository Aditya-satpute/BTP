"""Generate reviewable vapor-plug pseudo-labels from a PHP video.

This is an annotation accelerator, not a ground-truth generator.  It exports
vapor instances, a derived liquid/vapor phase mask, YOLO segmentation labels,
and a manifest that routes uncertain frames to human review.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import median_filter

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.tube_analyzer import (  # noqa: E402
    _extract_signals,
    build_persistent_mask,
    find_runs,
    tube_path,
    valid_path_mask,
)


def _draw_valid_tube(shape: tuple[int, int], path: np.ndarray, valid: np.ndarray, width: int) -> np.ndarray:
    mask = np.zeros(shape, dtype=np.uint8)
    for start, end in find_runs(valid, minimum=2, maximum=len(valid) + 1):
        cv2.polylines(mask, [path[start:end]], False, 255, width, cv2.LINE_8)
    return mask


def _instance_mask(shape: tuple[int, int], segment: np.ndarray, width: int) -> np.ndarray:
    mask = np.zeros(shape, dtype=np.uint8)
    cv2.polylines(mask, [segment], False, 255, width, cv2.LINE_8)
    if len(segment):
        radius = max(1, width // 2)
        cv2.circle(mask, tuple(segment[0]), radius, 255, -1, cv2.LINE_8)
        cv2.circle(mask, tuple(segment[-1]), radius, 255, -1, cv2.LINE_8)
    return mask


def _yolo_polygons(mask: np.ndarray) -> list[str]:
    height, width = mask.shape
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    labels: list[str] = []
    for contour in contours:
        if cv2.contourArea(contour) < 12:
            continue
        epsilon = max(1.0, 0.003 * cv2.arcLength(contour, True))
        polygon = cv2.approxPolyDP(contour, epsilon, True).reshape(-1, 2)
        if len(polygon) < 3:
            continue
        coordinates = " ".join(
            f"{x / width:.6f} {y / height:.6f}" for x, y in polygon
        )
        labels.append(f"0 {coordinates}")
    return labels


def generate(video_path: Path, output_dir: Path, every: int, max_frames: int | None) -> dict:
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise ValueError(f"Unable to open {video_path}")
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    capture.release()

    path = tube_path(width, height)
    signals, frame_total, fps, _, _ = _extract_signals(video_path, path)
    temporal_median = np.median(median_filter(signals, size=(3, 5)), axis=0)
    valid = valid_path_mask(path, temporal_median)
    persistent, score, _, threshold = build_persistent_mask(signals, valid)
    tube_width = max(10, int(round(width * 0.0095)))
    tube_mask = _draw_valid_tube((height, width), path, valid, tube_width)

    images_dir = output_dir / "images"
    labels_dir = output_dir / "labels"
    phase_dir = output_dir / "phase_masks"
    instance_dir = output_dir / "instance_masks"
    preview_dir = output_dir / "review_previews"
    for directory in (images_dir, labels_dir, phase_dir, instance_dir, preview_dir):
        directory.mkdir(parents=True, exist_ok=True)

    selected = list(range(0, len(persistent), max(1, every)))
    if max_frames is not None:
        selected = selected[:max_frames]
    selected_set = set(selected)
    manifest: list[dict] = []
    capture = cv2.VideoCapture(str(video_path))
    frame_index = 0
    exported = 0
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        if frame_index not in selected_set:
            frame_index += 1
            continue

        stem = f"{video_path.stem}_f{frame_index:06d}"
        runs = find_runs(persistent[frame_index])
        phase = np.full((height, width), 255, dtype=np.uint8)  # ignore/background
        phase[tube_mask > 0] = 1  # liquid slug
        instances = np.zeros((height, width), dtype=np.uint16)
        label_lines: list[str] = []
        confidences: list[float] = []
        for instance_id, (start, end) in enumerate(runs, start=1):
            mask = _instance_mask((height, width), path[start:end], tube_width)
            mask = cv2.bitwise_and(mask, tube_mask)
            instances[mask > 0] = instance_id
            phase[mask > 0] = 2  # vapor plug
            label_lines.extend(_yolo_polygons(mask))
            confidences.append(float(np.mean(score[frame_index, start:end]) / threshold))

        minimum_confidence = min(confidences, default=0.0)
        if not runs:
            review_status = "review"
        elif minimum_confidence >= 1.45:
            review_status = "auto_accept_candidate"
        elif minimum_confidence >= 1.05:
            review_status = "review"
        else:
            review_status = "reject_or_relabel"

        cv2.imwrite(str(images_dir / f"{stem}.jpg"), frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
        cv2.imwrite(str(phase_dir / f"{stem}.png"), phase)
        cv2.imwrite(str(instance_dir / f"{stem}.png"), instances)
        preview = frame.copy()
        color_layer = np.zeros_like(frame)
        color_layer[phase == 1] = (220, 150, 35)  # blue: liquid slug
        color_layer[phase == 2] = (80, 220, 80)   # green: vapor plug
        visible = phase != 255
        preview[visible] = cv2.addWeighted(
            frame[visible], 0.52, color_layer[visible], 0.48, 0
        )
        cv2.putText(
            preview,
            f"green=vapor plug  blue=liquid slug  {review_status}",
            (18, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (20, 20, 20), 3, cv2.LINE_AA,
        )
        cv2.putText(
            preview,
            f"green=vapor plug  blue=liquid slug  {review_status}",
            (18, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (245, 245, 245), 1, cv2.LINE_AA,
        )
        cv2.imwrite(str(preview_dir / f"{stem}.jpg"), preview, [cv2.IMWRITE_JPEG_QUALITY, 94])
        (labels_dir / f"{stem}.txt").write_text("\n".join(label_lines), encoding="utf-8")
        manifest.append({
            "image": f"images/{stem}.jpg",
            "frame": frame_index,
            "time_s": round(frame_index / fps, 4),
            "vapor_plugs": len(runs),
            "minimum_score_ratio": round(minimum_confidence, 4),
            "status": review_status,
            "phase_encoding": {"1": "liquid_slug", "2": "vapor_plug", "255": "ignore"},
        })
        exported += 1
        frame_index += 1
    capture.release()

    metadata = {
        "source_video": str(video_path.resolve()),
        "fps": fps,
        "source_frames": frame_total,
        "exported_frames": exported,
        "sampling_interval_frames": every,
        "detector_threshold": threshold,
        "label_policy": (
            "Vapor plugs are proposed by persistent tube-constrained CV. "
            "Liquid slug is the valid tube interior minus vapor-plug masks. "
            "Clamp/occlusion and outside-tube pixels are ignored."
        ),
        "warning": "Pseudo-labels must be reviewed; do not use them as the validation set.",
        "frames": manifest,
    }
    (output_dir / "manifest.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (output_dir / "dataset.yaml").write_text(
        "path: .\ntrain: images\nval: images\nnames:\n  0: vapor_plug\n",
        encoding="utf-8",
    )
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--every", type=int, default=15, help="Export every Nth frame")
    parser.add_argument("--max-frames", type=int)
    args = parser.parse_args()
    result = generate(args.video, args.output, args.every, args.max_frames)
    print(json.dumps({
        "exported_frames": result["exported_frames"],
        "output": str(args.output.resolve()),
    }, indent=2))


if __name__ == "__main__":
    main()
