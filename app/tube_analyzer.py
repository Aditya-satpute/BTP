"""Tube-constrained computer-vision baseline for two-phase-flow videos.

Detection is performed along the physical U-tube centreline, not across the
full image. This prevents reflections, clamps, wires and background motion from
being reported as bubbles.
"""

from __future__ import annotations

import csv
import json
import math
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import cv2
import imageio_ffmpeg
import numpy as np
from scipy.ndimage import (
    binary_closing,
    binary_opening,
    gaussian_filter,
    gaussian_filter1d,
    label,
    median_filter,
)
from scipy.optimize import linear_sum_assignment
from scipy.signal import find_peaks


ProgressCallback = Callable[[float, str], None]


@dataclass
class Track:
    track_id: int
    centroid: tuple[float, float]
    last_frame: int
    missed: int = 0
    history: list[tuple[int, float, float]] = field(default_factory=list)


class CentroidTracker:
    def __init__(self, max_distance: float = 70.0, max_missed: int = 8) -> None:
        self.max_distance = max_distance
        self.max_missed = max_missed
        self.next_id = 1
        self.tracks: dict[int, Track] = {}

    def update(self, centroids: list[tuple[float, float]], frame_index: int) -> list[int]:
        if not centroids:
            for track in self.tracks.values():
                track.missed += 1
            self._prune()
            return []
        if not self.tracks:
            return [self._register(point, frame_index) for point in centroids]
        track_ids = list(self.tracks)
        previous = np.array([self.tracks[key].centroid for key in track_ids])
        current = np.array(centroids)
        distances = np.linalg.norm(previous[:, None, :] - current[None, :, :], axis=2)
        rows, cols = linear_sum_assignment(distances)
        assignments: dict[int, int] = {}
        matched: set[int] = set()
        for row, col in zip(rows, cols):
            if distances[row, col] > self.max_distance:
                continue
            track_id = track_ids[row]
            assignments[col] = track_id
            matched.add(track_id)
            track = self.tracks[track_id]
            track.centroid = centroids[col]
            track.last_frame = frame_index
            track.missed = 0
            track.history.append((frame_index, *centroids[col]))
        for track_id in track_ids:
            if track_id not in matched:
                self.tracks[track_id].missed += 1
        result = []
        for index, point in enumerate(centroids):
            result.append(assignments.get(index) or self._register(point, frame_index))
        self._prune()
        return result

    def _register(self, point: tuple[float, float], frame_index: int) -> int:
        track_id = self.next_id
        self.next_id += 1
        self.tracks[track_id] = Track(track_id, point, frame_index, history=[(frame_index, *point)])
        return track_id

    def _prune(self) -> None:
        for key in [key for key, value in self.tracks.items() if value.missed > self.max_missed]:
            del self.tracks[key]


def _round(value: float, digits: int = 3) -> float:
    return round(float(value), digits)


def _safe_mean(values: list[float]) -> float:
    return float(np.mean(values)) if values else 0.0


def tube_path(width: int, height: int) -> np.ndarray:
    """Return the calibrated U-tube centreline in image coordinates."""
    left_x, right_x = int(width * 0.435), int(width * 0.548)
    bend_y = int(height * 0.84)
    center_x = (left_x + right_x) // 2
    radius_x = (right_x - left_x) // 2
    radius_y = int(height * 0.115)
    points = [(left_x, y) for y in range(8, bend_y)]
    points.extend(
        (int(center_x + radius_x * math.cos(theta)), int(bend_y + radius_y * math.sin(theta)))
        for theta in np.linspace(math.pi, 0, 180)
    )
    points.extend((right_x, y) for y in range(bend_y - 1, 7, -1))
    return np.asarray(points, dtype=np.int32)


def valid_path_mask(path: np.ndarray, temporal_median: np.ndarray) -> np.ndarray:
    """Locate bright transverse clamps and exclude their full occlusion zones."""
    valid = np.ones(len(path), dtype=bool)
    smooth = gaussian_filter1d(temporal_median.astype(float), 4)
    # The first and last straight runs end where x stops being constant.
    left_end = int(np.where(path[:, 0] != path[0, 0])[0][0])
    right_start = int(np.where(path[:, 0] == path[-1, 0])[0][0])
    for start, end in ((0, left_end), (right_start, len(path))):
        segment = smooth[start:end]
        peaks, properties = find_peaks(
            segment,
            distance=70,
            prominence=18,
            height=np.percentile(segment, 55),
        )
        # Four clamps are visible on each leg in both supplied experiments.
        ranking = np.argsort(properties["prominences"])[::-1][:4]
        for peak in peaks[ranking] + start:
            valid[max(0, int(peak) - 22):min(len(valid), int(peak) + 23)] = False
    return valid


def _path_distances(path: np.ndarray) -> np.ndarray:
    steps = np.linalg.norm(np.diff(path.astype(float), axis=0), axis=1)
    return np.concatenate(([0.0], np.cumsum(steps)))


def find_runs(active: np.ndarray, minimum: int = 5, maximum: int = 220) -> list[tuple[int, int]]:
    padded = np.pad(active.astype(np.int8), (1, 1))
    changes = np.diff(padded)
    starts = np.where(changes == 1)[0]
    ends = np.where(changes == -1)[0]
    return [(int(a), int(b)) for a, b in zip(starts, ends) if minimum <= b - a <= maximum]


def _persistent_candidate(
    score: np.ndarray,
    absolute: np.ndarray,
    valid: np.ndarray,
    threshold: float,
) -> np.ndarray:
    """Build coherent bubble regions in time × tube-position space."""
    mask = (score >= threshold) & (absolute >= 4.0) & valid[None, :]
    # Fill short detection gaps in both time and path direction, then remove
    # isolated compression/reflection flashes.
    time_padding = 4
    padded = np.pad(mask, ((time_padding, time_padding), (0, 0)), mode="edge")
    padded = binary_closing(padded, structure=np.ones((7, 17), dtype=bool))
    padded = binary_opening(padded, structure=np.ones((3, 3), dtype=bool))
    mask = padded[time_padding:-time_padding]
    components, total = label(mask)
    kept = np.zeros_like(mask)
    for component_id in range(1, total + 1):
        frame_indices, path_indices = np.where(components == component_id)
        duration = len(np.unique(frame_indices))
        span = int(path_indices.max() - path_indices.min()) if len(path_indices) else 0
        if len(frame_indices) >= 35 and duration >= 5 and span >= 4:
            kept[frame_indices, path_indices] = True
    return kept


def build_persistent_mask(
    signals: np.ndarray,
    valid: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Select a stable, video-level segmentation instead of per-frame thresholds."""
    smoothed = median_filter(signals, size=(3, 5))
    baseline = np.median(smoothed, axis=0)
    absolute = np.abs(smoothed - baseline)
    mad = np.median(absolute, axis=0)
    score = gaussian_filter(
        absolute / (1.4826 * mad[None, :] + 3.0),
        sigma=(1.2, 1.8),
    )

    best: tuple[float, np.ndarray, float] | None = None
    # The videos are known to contain roughly 5–10 simultaneous bubbles. Use
    # that physical prior only to select sensitivity; persistence still decides
    # where every bubble is and prevents a forced per-frame count.
    for threshold in np.linspace(0.65, 1.15, 11):
        candidate = _persistent_candidate(score, absolute, valid, float(threshold))
        counts = np.asarray([len(find_runs(row)) for row in candidate], dtype=float)
        jumps = np.abs(np.diff(counts))
        median_count = float(np.median(counts)) if len(counts) else 0.0
        range_penalty = max(0.0, 5.0 - median_count) + max(0.0, median_count - 9.0)
        p90_count = float(np.percentile(counts, 90)) if len(counts) else 0.0
        target_penalty = abs(median_count - 7.0) * 0.55
        upper_tail_penalty = max(0.0, p90_count - 10.0) * 2.0
        jump_penalty = float(np.mean(jumps)) if len(jumps) else 0.0
        large_jump_penalty = float(np.sum(jumps >= 3)) * 0.08
        objective = (
            range_penalty * 5.0
            + target_penalty
            + upper_tail_penalty
            + jump_penalty
            + large_jump_penalty
        )
        if best is None or objective < best[0]:
            best = (objective, candidate, float(threshold))
    assert best is not None
    return best[1], score, absolute, best[2]


def _capsule_geometry(length: float, diameter: float) -> tuple[float, float]:
    diameter = min(diameter, max(length, 1.0))
    radius = diameter / 2.0
    straight = max(0.0, length - diameter)
    area = math.pi * radius * radius + straight * diameter
    perimeter = math.pi * diameter + 2.0 * straight
    circularity = min(1.0, 4.0 * math.pi * area / max(perimeter * perimeter, 1.0))
    return area, circularity


def _save_processing_stages(
    video_path: Path,
    output_dir: Path,
    path: np.ndarray,
    valid_path: np.ndarray,
    contrast: np.ndarray,
    persistent_mask: np.ndarray,
) -> list[dict]:
    """Save visual evidence of the main processing stages for presentation."""
    stages: list[dict] = []
    capture = cv2.VideoCapture(str(video_path))
    ok, source = capture.read()
    capture.release()
    if ok:
        roi = source.copy()
        cv2.polylines(roi, [path], False, (190, 210, 60), 3, cv2.LINE_AA)
        for start, end in find_runs(~valid_path, minimum=2, maximum=len(valid_path) + 1):
            cv2.polylines(roi, [path[start:end]], False, (70, 90, 235), 6, cv2.LINE_AA)
        cv2.rectangle(roi, (16, 16), (455, 78), (12, 18, 25), -1)
        cv2.putText(roi, "STAGE 1  Tube region of interest", (28, 42), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (238, 244, 248), 1, cv2.LINE_AA)
        cv2.putText(roi, "teal: analysed centreline   red: ignored occlusions", (28, 66), cv2.FONT_HERSHEY_SIMPLEX, 0.43, (175, 195, 205), 1, cv2.LINE_AA)
        filename = "stage_01_tube_roi.jpg"
        cv2.imwrite(str(output_dir / filename), roi, [cv2.IMWRITE_JPEG_QUALITY, 94])
        stages.append({
            "filename": filename,
            "title": "Tube ROI and clamp exclusion",
            "description": "Only the tube centreline is analysed; clamps and hidden regions are ignored.",
        })

    normalized = cv2.normalize(contrast, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    heatmap = cv2.applyColorMap(normalized, cv2.COLORMAP_TURBO)
    heatmap = cv2.resize(heatmap, (1200, 420), interpolation=cv2.INTER_AREA)
    heatmap = cv2.copyMakeBorder(heatmap, 58, 46, 28, 28, cv2.BORDER_CONSTANT, value=(12, 18, 25))
    cv2.putText(heatmap, "STAGE 2  Time-tube intensity change map", (32, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (238, 244, 248), 1, cv2.LINE_AA)
    cv2.putText(heatmap, "tube position ->", (1000, 505), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (170, 190, 202), 1, cv2.LINE_AA)
    cv2.putText(heatmap, "time flows downward", (32, 505), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (170, 190, 202), 1, cv2.LINE_AA)
    filename = "stage_02_time_tube_map.jpg"
    cv2.imwrite(str(output_dir / filename), heatmap, [cv2.IMWRITE_JPEG_QUALITY, 94])
    stages.append({
        "filename": filename,
        "title": "Spatiotemporal signal map",
        "description": "Video frames are converted into time versus tube-position intensity changes.",
    })

    mask_image = np.zeros((*persistent_mask.shape, 3), dtype=np.uint8)
    mask_image[:] = (14, 22, 28)
    mask_image[persistent_mask] = (190, 220, 70)
    mask_image[:, ~valid_path] = (45, 52, 62)
    mask_image = cv2.resize(mask_image, (1200, 420), interpolation=cv2.INTER_NEAREST)
    mask_image = cv2.copyMakeBorder(mask_image, 58, 46, 28, 28, cv2.BORDER_CONSTANT, value=(12, 18, 25))
    cv2.putText(mask_image, "STAGE 3  Persistent vapor-plug regions", (32, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (238, 244, 248), 1, cv2.LINE_AA)
    cv2.putText(mask_image, "green: retained multi-frame regions   grey: ignored tube positions", (32, 505), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (170, 190, 202), 1, cv2.LINE_AA)
    filename = "stage_03_persistence_mask.jpg"
    cv2.imwrite(str(output_dir / filename), mask_image, [cv2.IMWRITE_JPEG_QUALITY, 94])
    stages.append({
        "filename": filename,
        "title": "Persistence filtering",
        "description": "Short flashes are removed; only coherent regions lasting across multiple frames remain.",
    })
    return stages


def _extract_signals(video_path: Path, path: np.ndarray) -> tuple[np.ndarray, int, float, int, int]:
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise ValueError(f"Unable to open video: {video_path.name}")
    expected = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = float(capture.get(cv2.CAP_PROP_FPS)) or 30.0
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    xs, ys = path[:, 0], path[:, 1]
    signals = []
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        gray = cv2.medianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), 5)
        signals.append(gray[ys, xs])
    capture.release()
    if not signals:
        raise ValueError("No readable frames were found in this video.")
    return np.asarray(signals, dtype=np.float32), expected, fps, width, height


def analyze_video(
    video_path: Path,
    output_dir: Path,
    mm_per_pixel: float | None = None,
    progress: ProgressCallback | None = None,
) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    probe = cv2.VideoCapture(str(video_path))
    if not probe.isOpened():
        raise ValueError(f"Unable to open video: {video_path.name}")
    width = int(probe.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(probe.get(cv2.CAP_PROP_FRAME_HEIGHT))
    probe.release()
    path = tube_path(width, height)
    distances = _path_distances(path)
    tube_diameter_px = max(10.0, width * 0.0095)

    if progress:
        progress(0.03, "Learning the tube intensity baseline")
    signals, expected_frames, fps, width, height = _extract_signals(video_path, path)
    temporal_median = np.median(median_filter(signals, size=(3, 5)), axis=0)
    valid_path = valid_path_mask(path, temporal_median)
    if progress:
        progress(0.08, "Building persistent spatiotemporal bubble regions")
    persistent_mask, score_map, contrast, global_threshold = build_persistent_mask(
        signals, valid_path
    )
    processing_stages = _save_processing_stages(
        video_path, output_dir, path, valid_path, contrast, persistent_mask
    )

    capture = cv2.VideoCapture(str(video_path))
    raw_annotated_path = output_dir / "annotated_raw.mp4"
    annotated_path = output_dir / "annotated.mp4"
    writer = cv2.VideoWriter(str(raw_annotated_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
    tracker = CentroidTracker(max_distance=75.0, max_missed=6)
    previous_by_track: dict[int, tuple[int, float, float]] = {}
    detections: list[dict] = []
    frames: list[dict] = []
    annotation_frames: list[dict] = []
    keyframe_indices = {
        int(round((max(expected_frames, 1) - 1) * fraction))
        for fraction in (0.10, 0.30, 0.50, 0.70, 0.90)
    }
    frame_index = 0

    while True:
        ok, frame = capture.read()
        if not ok or frame_index >= len(contrast):
            break
        row = contrast[frame_index]
        score_row = score_map[frame_index]
        runs = find_runs(persistent_mask[frame_index])
        positions = [float((start + end - 1) / 2) for start, end in runs]
        track_ids = tracker.update([(position, 0.0) for position in positions], frame_index)
        frame_objects: list[dict] = []
        frame_speeds: list[float] = []
        frame_vertical: list[float] = []
        cv2.polylines(frame, [path], False, (77, 94, 101), 1, cv2.LINE_AA)

        for (start, end), position, track_id in zip(runs, positions, track_ids):
            midpoint = min(len(path) - 1, int(round(position)))
            length_px = max(1.0, float(distances[end - 1] - distances[start]))
            area, circularity = _capsule_geometry(length_px, tube_diameter_px)
            aspect_ratio = max(1.0, length_px / tube_diameter_px)
            # Both compact and elongated regions are vapor plugs.  "Liquid
            # slug" is reserved for the valid tube interior outside these
            # vapor masks; it is not an elongated-bubble class.
            classification = (
                "elongated-vapor-plug" if aspect_ratio >= 2.4
                else "compact-vapor-plug"
            )
            contrast_ratio = float(np.mean(score_row[start:end]) / global_threshold)
            confidence = min(0.95, 0.55 + 0.40 * max(0.0, min(1.0, (contrast_ratio - 1.0) / 1.5)))
            speed_px_s = 0.0
            vertical_px_s = 0.0
            previous = previous_by_track.get(track_id)
            if previous:
                previous_frame, previous_position, previous_y = previous
                dt = max((frame_index - previous_frame) / fps, 1.0 / fps)
                previous_index = min(len(path) - 1, int(round(previous_position)))
                speed_px_s = abs(float(distances[midpoint] - distances[previous_index])) / dt
                vertical_px_s = -(float(path[midpoint, 1]) - previous_y) / dt
            previous_by_track[track_id] = (frame_index, position, float(path[midpoint, 1]))
            frame_speeds.append(speed_px_s)
            frame_vertical.append(vertical_px_s)
            detection = {
                "time_s": _round(frame_index / fps), "track_id": track_id,
                "path_start": start, "path_end": end,
                "cx": float(path[midpoint, 0]), "cy": float(path[midpoint, 1]),
                "length_px": _round(length_px), "area_px2": _round(area),
                "equivalent_diameter_px": _round(math.sqrt(4.0 * area / math.pi)),
                "aspect_ratio": _round(aspect_ratio), "circularity": _round(circularity),
                "solidity": 1.0, "confidence": _round(confidence), "class": classification,
                "speed_px_s": _round(speed_px_s), "vertical_velocity_px_s": _round(vertical_px_s),
            }
            if mm_per_pixel:
                detection.update(
                    length_mm=_round(length_px * mm_per_pixel),
                    equivalent_diameter_mm=_round(detection["equivalent_diameter_px"] * mm_per_pixel),
                    speed_mm_s=_round(speed_px_s * mm_per_pixel),
                )
            detections.append(detection)
            frame_objects.append(detection)
            color = (44, 210, 184) if classification == "compact-vapor-plug" else (74, 155, 255)
            segment = path[start:end]
            cv2.polylines(frame, [segment], False, color, 5, cv2.LINE_AA)
            cv2.circle(frame, tuple(path[start]), 3, color, -1, cv2.LINE_AA)
            cv2.circle(frame, tuple(path[end - 1]), 3, color, -1, cv2.LINE_AA)
            label_x, label_y = map(int, path[midpoint])
            cv2.putText(frame, f"#{track_id} {classification.split('-')[0]} {confidence:.2f}", (label_x + 8, max(18, label_y - 3)), cv2.FONT_HERSHEY_SIMPLEX, 0.40, color, 1, cv2.LINE_AA)

        compact_count = sum(item["class"] == "compact-vapor-plug" for item in frame_objects)
        elongated_count = len(frame_objects) - compact_count
        frames.append({
            "frame": frame_index, "time_s": _round(frame_index / fps),
            "object_count": len(frame_objects),
            "compact_vapor_count": compact_count,
            "elongated_vapor_count": elongated_count,
            "mean_area_px2": _round(_safe_mean([item["area_px2"] for item in frame_objects])),
            "mean_diameter_px": _round(_safe_mean([item["equivalent_diameter_px"] for item in frame_objects])),
            "mean_aspect_ratio": _round(_safe_mean([item["aspect_ratio"] for item in frame_objects])),
            "mean_circularity": _round(_safe_mean([item["circularity"] for item in frame_objects])),
            "mean_speed_px_s": _round(_safe_mean(frame_speeds)),
            "vertical_velocity_px_s": _round(_safe_mean(frame_vertical)),
            "motion_occupancy": _round(sum(end - start for start, end in runs) / max(np.count_nonzero(valid_path), 1), 5),
        })
        cv2.rectangle(frame, (16, 16), (342, 76), (12, 18, 25), -1)
        cv2.putText(frame, f"t = {frame_index / fps:05.2f}s", (28, 41), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (238, 244, 248), 1, cv2.LINE_AA)
        cv2.putText(frame, f"persistent bubbles {len(frame_objects)}   sensitivity {global_threshold:.2f}", (28, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (170, 190, 202), 1, cv2.LINE_AA)
        if frame_index in keyframe_indices:
            filename = f"annotation_frame_{frame_index:06d}.jpg"
            cv2.imwrite(
                str(output_dir / filename),
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, 94],
            )
            annotation_frames.append({
                "filename": filename,
                "frame": frame_index,
                "time_s": _round(frame_index / fps),
                "vapor_plugs": len(frame_objects),
            })
        writer.write(frame)
        frame_index += 1
        if progress and frame_index % 20 == 0:
            progress(0.14 + 0.80 * frame_index / max(expected_frames, 1), "Tracking persistent bubbles inside the tube")

    capture.release()
    writer.release()
    subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
            "-i", str(raw_annotated_path), "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(annotated_path),
        ],
        check=True,
    )
    raw_annotated_path.unlink(missing_ok=True)

    # Keep raw frame metrics in CSV/JSON, and add a robust 0.5 s median series
    # specifically for interpretable plots. This suppresses single-frame
    # segmentation noise without inventing intermediate values.
    smoothing_frames = max(3, int(round(fps * 0.5)))
    if smoothing_frames % 2 == 0:
        smoothing_frames += 1
    for key in (
        "object_count",
        "mean_diameter_px",
        "mean_aspect_ratio",
        "mean_circularity",
        "mean_speed_px_s",
        "vertical_velocity_px_s",
    ):
        values = np.asarray([float(row[key]) for row in frames], dtype=float)
        smoothed = median_filter(values, size=smoothing_frames, mode="nearest")
        for row, value in zip(frames, smoothed):
            row[f"smoothed_{key}"] = _round(value)
    if mm_per_pixel:
        for row in frames:
            row["smoothed_mean_diameter_mm"] = _round(
                row["smoothed_mean_diameter_px"] * mm_per_pixel
            )
            row["smoothed_mean_speed_mm_s"] = _round(
                row["smoothed_mean_speed_px_s"] * mm_per_pixel
            )
            row["smoothed_vertical_velocity_mm_s"] = _round(
                row["smoothed_vertical_velocity_px_s"] * mm_per_pixel
            )
    counts = [row["object_count"] for row in frames]
    count_jumps = np.abs(np.diff(np.asarray(counts, dtype=float)))
    valid_speeds = [float(item["speed_px_s"]) for item in detections if 0 < item["speed_px_s"] < 1200]
    cutoff = float(np.percentile(valid_speeds, 95)) if valid_speeds else 0.0
    speeds = [value for value in valid_speeds if value <= cutoff]
    elongated_detections = [item for item in detections if item["class"] == "elongated-vapor-plug"]
    compact_detections = [item for item in detections if item["class"] == "compact-vapor-plug"]
    vertical = median_filter(np.asarray([row["vertical_velocity_px_s"] for row in frames]), size=9)
    meaningful = vertical[np.abs(vertical) > 4]
    reversals = int(np.count_nonzero(np.diff(np.sign(meaningful)))) if len(meaningful) > 1 else 0
    elongated_fraction = len(elongated_detections) / max(len(detections), 1)
    mean_vapor_occupancy = _safe_mean([row["motion_occupancy"] for row in frames]) * 100
    mean_liquid_occupancy = max(0.0, 100.0 - mean_vapor_occupancy)
    duration_s = frame_index / fps
    reversal_rate = reversals / max(duration_s, 0.001)
    if reversal_rate >= 1.0:
        motion_interpretation = "Frequent direction reversals indicate strongly oscillatory vapor-plug/liquid-slug motion."
    elif reversal_rate >= 0.35:
        motion_interpretation = "Intermittent reversals indicate mixed directional and oscillatory plug motion."
    else:
        motion_interpretation = "Few reversals indicate predominantly one-directional motion in this interval."
    mean_aspect = _safe_mean([float(item["aspect_ratio"]) for item in detections])
    mean_circularity = _safe_mean([float(item["circularity"]) for item in detections])
    if elongated_fraction >= 0.42:
        shape_interpretation = "Elongated vapor plugs dominate, consistent with plug-flow behaviour."
    elif mean_aspect >= 1.8 or mean_circularity < 0.8:
        shape_interpretation = "Frequent elongation suggests a transition from compact to elongated vapor plugs."
    else:
        shape_interpretation = "Mostly compact regions suggest predominantly compact vapor plugs."
    summary = {
        "video": video_path.name, "duration_s": _round(frame_index / fps), "fps": _round(fps),
        "resolution": f"{width} × {height}", "frames_analyzed": frame_index,
        "unique_tracks": len({item["track_id"] for item in detections}), "detections": len(detections),
        "compact_vapor_detections": len(compact_detections),
        "elongated_vapor_detections": len(elongated_detections),
        "median_bubbles_per_frame": _round(float(np.median(counts)) if counts else 0.0, 1),
        "p10_bubbles_per_frame": _round(float(np.percentile(counts, 10)) if counts else 0.0, 1),
        "p90_bubbles_per_frame": _round(float(np.percentile(counts, 90)) if counts else 0.0, 1),
        "max_bubbles_per_frame": max(counts, default=0),
        "elongated_vapor_fraction": _round(elongated_fraction),
        "mean_vapor_occupancy": _round(mean_vapor_occupancy),
        "mean_liquid_occupancy": _round(mean_liquid_occupancy),
        "mean_frame_count_change": _round(float(np.mean(count_jumps)) if len(count_jumps) else 0.0),
        "large_frame_count_jumps": int(np.sum(count_jumps >= 3)),
        "persistence_threshold": _round(global_threshold),
        "mean_equivalent_diameter_px": _round(_safe_mean([float(item["equivalent_diameter_px"]) for item in detections])),
        "mean_aspect_ratio": _round(_safe_mean([float(item["aspect_ratio"]) for item in detections])),
        "mean_circularity": _round(_safe_mean([float(item["circularity"]) for item in detections])),
        "mean_speed_px_s": _round(_safe_mean(speeds)), "peak_speed_px_s": _round(max(speeds, default=0.0)),
        "oscillation_reversals": reversals,
        "reversal_rate_hz": _round(reversal_rate),
        "smoothing_window_frames": smoothing_frames,
        "smoothing_window_s": _round(smoothing_frames / fps),
        "motion_interpretation": motion_interpretation,
        "shape_interpretation": shape_interpretation,
        "motion_index": _round(mean_vapor_occupancy),
        "flow_regime": "elongated vapor-plug dominant" if elongated_fraction >= 0.42 else "compact / transitional vapor plugs",
        "calibrated": bool(mm_per_pixel), "mm_per_pixel": mm_per_pixel,
        "method": "Persistent time–tube segmentation + spatiotemporal morphology + assignment tracking",
        "caveat": "Detections use multi-frame persistence inside the visible tube. Expert masks are still required for scientific validation.",
    }
    if mm_per_pixel:
        summary["mean_equivalent_diameter_mm"] = _round(summary["mean_equivalent_diameter_px"] * mm_per_pixel)
        summary["mean_speed_mm_s"] = _round(summary["mean_speed_px_s"] * mm_per_pixel)
    result = {
        "summary": summary,
        "series": frames,
        "detections": detections,
        "annotation_frames": annotation_frames,
        "processing_stages": processing_stages,
    }
    (output_dir / "analysis.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    with (output_dir / "metrics.csv").open("w", newline="", encoding="utf-8") as handle:
        csv_writer = csv.DictWriter(handle, fieldnames=list(frames[0]) if frames else ["frame"])
        csv_writer.writeheader()
        csv_writer.writerows(frames)
    if progress:
        progress(1.0, "Tube-constrained analysis complete")
    return result

