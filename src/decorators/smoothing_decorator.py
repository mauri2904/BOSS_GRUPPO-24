
from .tracker_decorator import TrackerDecorator


class SmoothingDecorator(TrackerDecorator):

    def __init__(self, tracker, alpha=0.5):
        super().__init__(tracker)
        self.alpha = alpha
        self.previous_boxes = {}

    def update(self, detections, *args, **kwargs):

        results = self.tracker.update(detections, *args, **kwargs)

        corrected = []

        for detection in results:

            track_id = detection["track_id"]
            current_box = detection["bbox_xyxy"]

            if track_id in self.previous_boxes:

                previous_box = self.previous_boxes[track_id]

                new_box = []

                for i in range(4):
                    value = self.alpha * current_box[i] + (1 - self.alpha) * previous_box[i]
                    new_box.append(value)

            else:
                new_box = current_box.copy()

            new_detection = detection.copy()
            new_detection["bbox_xyxy"] = new_box

            self.previous_boxes[track_id] = new_box.copy()

            corrected.append(new_detection)

        return corrected
