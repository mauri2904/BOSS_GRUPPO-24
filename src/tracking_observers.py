

import json
from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass
from statistics import mean, pvariance
from math import hypot


@dataclass(frozen=True)
class TrackingEvent:
    frame_idx: int
    frame_data: dict
    detections: list
    tracking_seconds: float = 0.0


class TrackingObserver(ABC):

    @abstractmethod
    def update(self, event):
        pass


class BossOutputObserver(TrackingObserver):

    def __init__(self, output_file):
        self.output_file = output_file

    def update(self, event):
        self.output_file.write(
            json.dumps(event.frame_data, ensure_ascii=False) + "\n"
        )


class TrackingStatisticsObserver(TrackingObserver):

    def __init__(self):
        self.processed_frames = 0
        self.total_tracked_detections = 0
        self.tracking_seconds = 0.0

    def update(self, event):
        self.processed_frames += 1
        self.total_tracked_detections += len(event.detections)
        self.tracking_seconds += event.tracking_seconds

    def summary(self, elapsed_seconds):
        n = self.processed_frames

        return {
            "processed_frames": n,
            "tracked_detections": self.total_tracked_detections,
            "tracking_seconds": round(self.tracking_seconds, 6),
            "total_pipeline_seconds": round(elapsed_seconds, 6),

            "average_tracking_ms_per_frame": (
                round(1000 * self.tracking_seconds / n, 3)
                if n else None
            ),

            "average_pipeline_ms_per_frame": (
                round(1000 * elapsed_seconds / n, 3)
                if n else None
            ),

            "tracking_fps": (
                round(n / self.tracking_seconds, 3)
                if self.tracking_seconds > 0 else None
            ),

            "pipeline_fps": (
                round(n / elapsed_seconds, 3)
                if elapsed_seconds > 0 else None
            ),
        }


class TrackingStabilityObserver(TrackingObserver):

    def __init__(self):
        self.tracks = defaultdict(list)

    def update(self, event):

        for detection in event.detections:

            if "track_id" not in detection:
                continue

            box = list(map(float, detection["bbox_xyxy"]))
            x1, y1, x2, y2 = box

            if x2 > x1 and y2 > y1:
                self.tracks[int(detection["track_id"])].append(
                    (event.frame_idx, box)
                )

    @staticmethod
    def _iou(a, b):

        x1 = max(a[0], b[0])
        y1 = max(a[1], b[1])
        x2 = min(a[2], b[2])
        y2 = min(a[3], b[3])

        intersection = (
            max(0.0, x2 - x1) *
            max(0.0, y2 - y1)
        )

        area_a = (a[2] - a[0]) * (a[3] - a[1])
        area_b = (b[2] - b[0]) * (b[3] - b[1])

        union = area_a + area_b - intersection

        return intersection / union if union > 0 else 0.0

    def summary(self, frame_step=1, source_fps=None):

        ious = []
        jitters = []
        area_relative_variances = []
        track_lengths = []
        duration_seconds = []

        for history in self.tracks.values():

            history = sorted(history, key=lambda x: x[0])

            track_lengths.append(len(history))

            if source_fps:
                first = history[0][0]
                last = history[-1][0]

                duration_seconds.append(
                    (last - first + frame_step) / source_fps
                )

            areas = [
                (b[2] - b[0]) * (b[3] - b[1])
                for _, b in history
            ]

            if len(areas) >= 2 and mean(areas) > 0:
                area_relative_variances.append(
                    pvariance(areas) / (mean(areas) ** 2)
                )

            for (f1, b1), (f2, b2) in zip(
                history, history[1:]
            ):

                if f2 - f1 == frame_step:
                    ious.append(self._iou(b1, b2))

            for (f1, b1), (f2, b2), (f3, b3) in zip(
                history, history[1:], history[2:]
            ):

                if (
                    f2 - f1 != frame_step
                    or f3 - f2 != frame_step
                ):
                    continue

                c1 = (
                    (b1[0] + b1[2]) / 2,
                    (b1[1] + b1[3]) / 2
                )

                c2 = (
                    (b2[0] + b2[2]) / 2,
                    (b2[1] + b2[3]) / 2
                )

                c3 = (
                    (b3[0] + b3[2]) / 2,
                    (b3[1] + b3[3]) / 2
                )

                delta_x = c3[0] - 2 * c2[0] + c1[0]
                delta_y = c3[1] - 2 * c2[1] + c1[1]

                diagonal = hypot(
                    b2[2] - b2[0],
                    b2[3] - b2[1]
                )

                if diagonal > 0:
                    jitters.append(
                        hypot(delta_x, delta_y) / diagonal
                    )

        def avg(values):
            return round(mean(values), 6) if values else None

        return {
            "tracks": len(self.tracks),
            "mean_consecutive_iou": avg(ious),
            "mean_normalized_jitter": avg(jitters),
            "mean_relative_area_variance": avg(
                area_relative_variances
            ),
            "mean_track_length_observed_frames": avg(
                track_lengths
            ),
            "mean_track_duration_seconds": avg(
                duration_seconds
            ),
            "iou_pairs": len(ious),
            "jitter_triplets": len(jitters),
        }
