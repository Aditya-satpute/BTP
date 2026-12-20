import unittest

from app.tube_analyzer import (
    CentroidTracker,
    _persistent_candidate,
    find_runs,
    tube_path,
    valid_path_mask,
)

import numpy as np


class CentroidTrackerTests(unittest.TestCase):
    def test_preserves_identity_for_small_motion(self) -> None:
        tracker = CentroidTracker(max_distance=20)
        first = tracker.update([(10.0, 10.0), (50.0, 50.0)], 0)
        second = tracker.update([(12.0, 11.0), (48.0, 52.0)], 1)
        self.assertEqual(first, second)

    def test_creates_identity_for_distant_object(self) -> None:
        tracker = CentroidTracker(max_distance=10)
        first = tracker.update([(5.0, 5.0)], 0)
        second = tracker.update([(100.0, 100.0)], 1)
        self.assertNotEqual(first[0], second[0])

    def test_detector_only_returns_active_runs(self) -> None:
        active = np.zeros(100, dtype=bool)
        active[10:20] = True
        active[50:54] = True
        self.assertEqual(find_runs(active), [(10, 20)])

    def test_tube_mask_excludes_clamps(self) -> None:
        path = tube_path(1280, 720)
        baseline = np.full(len(path), 60.0)
        for peak in (100, 220, 360, 500, 880, 1000, 1140, 1280):
            baseline[max(0, peak - 6):peak + 7] = 180.0
        valid = valid_path_mask(path, baseline)
        self.assertTrue(np.any(valid))
        self.assertTrue(np.any(~valid))

    def test_persistence_fills_short_detection_gap(self) -> None:
        score = np.zeros((30, 100), dtype=float)
        absolute = np.zeros_like(score)
        score[5:22, 30:55] = 2.0
        absolute[5:22, 30:55] = 12.0
        score[12, 30:55] = 0.0
        absolute[12, 30:55] = 0.0
        mask = _persistent_candidate(score, absolute, np.ones(100, dtype=bool), 1.0)
        self.assertTrue(np.any(mask[12, 30:55]))

    def test_persistence_removes_one_frame_flash(self) -> None:
        score = np.zeros((30, 100), dtype=float)
        absolute = np.zeros_like(score)
        score[10, 30:55] = 3.0
        absolute[10, 30:55] = 20.0
        mask = _persistent_candidate(score, absolute, np.ones(100, dtype=bool), 1.0)
        self.assertFalse(np.any(mask))


if __name__ == "__main__":
    unittest.main()
