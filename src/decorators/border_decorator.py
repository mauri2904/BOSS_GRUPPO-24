
from .tracker_decorator import TrackerDecorator


class BorderDecorator(TrackerDecorator):

    def __init__(self, tracker, image_shape):
        super().__init__(tracker)
        self.height, self.width = image_shape

    def update(self, detections, *args, **kwargs):

        results = self.tracker.update(detections, *args, **kwargs)
        
        corrected = []

        for detection in results:

            x1, y1, x2, y2 = detection["bbox_xyxy"]

            x1 = max(0, min(x1, self.width))
            x2 = max(0, min(x2, self.width))
            y1 = max(0, min(y1, self.height))
            y2 = max(0, min(y2, self.height))

            if x2 <= x1 or y2 <= y1:
                continue

            new_detection = detection.copy()
            new_detection["bbox_xyxy"] = [x1, y1, x2, y2]

            corrected.append(new_detection)

        return corrected
