
from deep_sort_realtime.deepsort_tracker import DeepSort


class DeepSORTTracker:

    def __init__(self):
        self.tracker = DeepSort(
            max_age=30,
            n_init=3,
            nms_max_overlap=1.0,
            max_cosine_distance=0.4,
            max_iou_distance=0.7,
            embedder="mobilenet",
            embedder_gpu=False
        )

    def update(self, detections, frame):

        if frame is None:
            raise ValueError("Frame image is missing")

        original_detections = []
        boss_detections = []

        frame_height, frame_width = frame.shape[:2]

        for detection in detections:

            x1, y1, x2, y2 = detection["bbox_xyxy"]

            width = x2 - x1
            height = y2 - y1

            if width <= 0 or height <= 0:
                continue

            if (
                x2 <= 0
                or y2 <= 0
                or x1 >= frame_width
                or y1 >= frame_height
            ):
                continue

            original_detections.append((
                [x1, y1, width, height],
                float(detection["score"]),
                detection["cls"]
            ))

            boss_detections.append(detection.copy())

        tracks = self.tracker.update_tracks(
            original_detections,
            frame=frame,
            others=boss_detections
        )

        tracked_detections = []

        for track in tracks:

            if not track.is_confirmed():
                continue

            if track.time_since_update != 0:
                continue

            boss_detection = track.get_det_supplementary()

            if boss_detection is None:
                continue

            tracked_detection = boss_detection.copy()
            tracked_detection["track_id"] = int(track.track_id)

            tracked_detections.append(tracked_detection)

        return tracked_detections