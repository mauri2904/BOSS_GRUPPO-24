

from types import SimpleNamespace
from ultralytics.trackers.byte_tracker import BYTETracker
from ultralytics.engine.results import Boxes
import numpy as np


class ByteTrackTracker:

    def __init__(self, video_mode=False):

        if video_mode:

            # Parametri specifici per video e webcam
            config = SimpleNamespace(
                track_high_thresh=0.35,
                track_low_thresh=0.10,
                new_track_thresh=0.55,
                track_buffer=30,
                match_thresh=0.65,
                fuse_score=True
            )

        else:

            # Parametri originali per MOT17
            config = SimpleNamespace(
                track_high_thresh=0.5,
                track_low_thresh=0.1,
                new_track_thresh=0.5,
                track_buffer=30,
                match_thresh=0.8,
                fuse_score=True
            )

        self.tracker = BYTETracker(args=config)

    def update(self, detections, image_shape):

        byte_detections = []

        for detection in detections:

            x1, y1, x2, y2 = detection["bbox_xyxy"]

            score = float(detection["score"])

            byte_detections.append([
                x1, y1, x2, y2, score, 0
            ])

        byte_array = np.array(
            byte_detections,
            dtype=np.float32
        ).reshape(-1, 6)

        boxes = Boxes(
            byte_array,
            orig_shape=image_shape
        )

        tracks = self.tracker.update(boxes)

        tracked_detections = []

        for track in tracks:

            detection_index = int(track[7])
            track_id = int(track[4])

            tracked_detection = detections[
                detection_index
            ].copy()

            tracked_detection["track_id"] = track_id

            tracked_detections.append(
                tracked_detection
            )

        return tracked_detections
