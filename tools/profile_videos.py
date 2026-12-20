"""Create lightweight metadata and contact sheets for the supplied experiments."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
VIDEO_DIR = ROOT / "Videos"
OUTPUT_DIR = ROOT / "artifacts" / "profiles"


def profile_video(path: Path) -> dict:
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise RuntimeError(f"Unable to open {path}")

    frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = float(capture.get(cv2.CAP_PROP_FPS)) or 1.0
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    sample_indices = np.linspace(0, max(frames - 1, 0), 12, dtype=int)
    thumbs: list[np.ndarray] = []

    for frame_index in sample_indices:
        capture.set(cv2.CAP_PROP_POS_FRAMES, int(frame_index))
        ok, frame = capture.read()
        if not ok:
            continue
        target_width = 320
        scale = target_width / width
        thumb = cv2.resize(frame, (target_width, int(height * scale)))
        cv2.putText(
            thumb,
            f"{frame_index / fps:.2f}s",
            (10, 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 255),
            2,
            cv2.LINE_AA,
        )
        thumbs.append(thumb)
    capture.release()

    if thumbs:
        rows = []
        for start in range(0, len(thumbs), 3):
            row = thumbs[start : start + 3]
            while len(row) < 3:
                row.append(np.zeros_like(thumbs[0]))
            rows.append(np.hstack(row))
        sheet = np.vstack(rows)
        cv2.imwrite(str(OUTPUT_DIR / f"{path.stem}_contact.jpg"), sheet)

    return {
        "file": path.name,
        "frames": frames,
        "fps": round(fps, 4),
        "duration_seconds": round(frames / fps, 4),
        "width": width,
        "height": height,
    }


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    metadata = [profile_video(path) for path in sorted(VIDEO_DIR.glob("*.mp4"))]
    output = OUTPUT_DIR / "metadata.json"
    output.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
