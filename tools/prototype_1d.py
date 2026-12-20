"""Evaluate tube-centreline segmentation against the supplied samples."""

from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import binary_closing, binary_opening, median_filter


ROOT = Path(__file__).resolve().parents[1]


def tube_path(width: int, height: int) -> list[tuple[int, int]]:
    left_x, right_x = int(width * 0.435), int(width * 0.548)
    bend_y = int(height * 0.84)
    center_x = (left_x + right_x) // 2
    rx, ry = (right_x - left_x) // 2, int(height * 0.115)
    path = [(left_x, y) for y in range(8, bend_y)]
    path += [
        (int(center_x + rx * np.cos(t)), int(bend_y + ry * np.sin(t)))
        for t in np.linspace(np.pi, 0, 180)
    ]
    path += [(right_x, y) for y in range(bend_y - 1, 7, -1)]
    return path


def valid_path_mask(path: list[tuple[int, int]], midpoint: int) -> np.ndarray:
    valid = np.ones(len(path), dtype=bool)
    left_blocks = ((120, 175), (235, 280), (385, 435), (495, 545))
    right_blocks = ((110, 170), (180, 235), (375, 435), (490, 545))
    for index, (x, y) in enumerate(path):
        blocks = left_blocks if x < midpoint else right_blocks
        if any(start <= y <= end for start, end in blocks):
            valid[index] = False
    return valid


def runs(binary: np.ndarray) -> list[tuple[int, int]]:
    padded = np.pad(binary.astype(np.int8), (1, 1))
    changes = np.diff(padded)
    starts, ends = np.where(changes == 1)[0], np.where(changes == -1)[0]
    return [(int(a), int(b)) for a, b in zip(starts, ends) if 5 <= b - a <= 220]


def evaluate(video: Path) -> None:
    cap = cv2.VideoCapture(str(video))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    path = tube_path(width, height)
    valid = valid_path_mask(path, width // 2)
    frames, signals = [], []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        frames.append(frame)
        signals.append([np.median(gray[max(y - 2, 0):y + 3, max(x - 2, 0):x + 3]) for x, y in path])
    cap.release()
    signal = median_filter(np.array(signals, np.float32), size=(1, 5))
    temporal_median = np.median(signal, axis=0)
    delta = np.abs(signal - temporal_median)
    print(video.name)
    for percentile in (88, 90, 92, 94):
        counts = []
        for row in delta:
            threshold = max(7.0, float(np.percentile(row[valid], percentile)))
            active = (row >= threshold) & valid
            active = binary_opening(active, structure=np.ones(3))
            active = binary_closing(active, structure=np.ones(9))
            counts.append(len(runs(active)))
        print(percentile, "median", np.median(counts), "p10", np.percentile(counts, 10), "p90", np.percentile(counts, 90), "max", max(counts))

    out = ROOT / "artifacts" / "debug" / f"{video.stem}_1d.jpg"
    frame_index = len(frames) // 2
    frame = frames[frame_index].copy()
    row = delta[frame_index]
    threshold = max(7.0, float(np.percentile(row[valid], 90)))
    active = binary_closing(binary_opening((row >= threshold) & valid, np.ones(3)), np.ones(9))
    cv2.polylines(frame, [np.array(path, np.int32)], False, (90, 90, 90), 1)
    for start, end in runs(active):
        segment = np.array(path[start:end], np.int32)
        cv2.polylines(frame, [segment], False, (0, 220, 255), 5)
        x, y = path[(start + end) // 2]
        cv2.putText(frame, str(end - start), (x + 6, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 220, 255), 1)
    cv2.imwrite(str(out), frame)


if __name__ == "__main__":
    for path in sorted((ROOT / "Videos").glob("*.mp4")):
        evaluate(path)
