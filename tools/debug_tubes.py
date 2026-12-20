"""Generate coordinate and temporal-variation views for tube-mask tuning."""

from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "debug"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for video in sorted((ROOT / "Videos").glob("*.mp4")):
        cap = cv2.VideoCapture(str(video))
        count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        frames = []
        for index in np.linspace(0, count - 1, 50, dtype=int):
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(index))
            ok, frame = cap.read()
            if ok:
                frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
        cap.set(cv2.CAP_PROP_POS_FRAMES, count // 2)
        ok, middle = cap.read()
        cap.release()
        if not ok or not frames:
            continue

        stack = np.stack(frames).astype(np.float32)
        std = np.std(stack, axis=0)
        std = np.clip(std * 8, 0, 255).astype(np.uint8)
        std = cv2.applyColorMap(std, cv2.COLORMAP_TURBO)
        x0, x1 = 480, 800
        grid = middle[:, x0:x1].copy()
        for x in range(500, 801, 20):
            local = x - x0
            cv2.line(grid, (local, 0), (local, grid.shape[0] - 1), (0, 190, 255), 1)
            cv2.putText(grid, str(x), (local + 2, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
        for y in range(0, 721, 40):
            cv2.line(grid, (0, y), (grid.shape[1] - 1, y), (0, 190, 255), 1)
            cv2.putText(grid, str(y), (2, max(14, y - 3)), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
        cv2.imwrite(str(OUT / f"{video.stem}_grid.jpg"), grid)
        cv2.imwrite(str(OUT / f"{video.stem}_std.jpg"), std[:, x0:x1])

        height, width = middle.shape[:2]
        left_x, right_x = int(width * 0.435), int(width * 0.548)
        bend_y = int(height * 0.84)
        center_x = (left_x + right_x) // 2
        radius_x = (right_x - left_x) // 2
        radius_y = int(height * 0.115)
        path = [(left_x, y) for y in range(8, bend_y)]
        path += [
            (
                int(center_x + radius_x * np.cos(theta)),
                int(bend_y + radius_y * np.sin(theta)),
            )
            for theta in np.linspace(np.pi, 0, 180)
        ]
        path += [(right_x, y) for y in range(bend_y - 1, 7, -1)]
        overlay = middle.copy()
        cv2.polylines(overlay, [np.array(path, np.int32)], False, (0, 255, 255), 2)
        cv2.imwrite(str(OUT / f"{video.stem}_path.jpg"), overlay[:, x0:x1])

        cap = cv2.VideoCapture(str(video))
        signals = []
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            signals.append([np.mean(gray[max(0, y - 2):y + 3, max(0, x - 2):x + 3]) for x, y in path])
        cap.release()
        signal = np.array(signals, np.float32).T
        signal = cv2.normalize(signal, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
        signal = cv2.resize(signal, (signal.shape[1] * 2, signal.shape[0]), interpolation=cv2.INTER_NEAREST)
        cv2.imwrite(str(OUT / f"{video.stem}_kymograph.jpg"), signal)


if __name__ == "__main__":
    main()
