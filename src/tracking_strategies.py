
from tracking_strategy import TrackingStrategy

from trackers.iou_tracker import IoUTracker
from trackers.deepsort_tracker import DeepSORTTracker
from trackers.bytetrack_tracker import ByteTrackTracker


class IoUStrategy(TrackingStrategy):

    def __init__(self):
        self.tracker = IoUTracker()

    def update(self, detections, frame=None):
        return self.tracker.update(detections)


class DeepSORTStrategy(TrackingStrategy):

    def __init__(self):
        self.tracker = DeepSORTTracker()

    def update(self, detections, frame=None):

        if frame is None:
            raise ValueError(
                "DeepSORT richiede l'immagine del frame"
            )

        return self.tracker.update(
            detections,
            frame
        )


class ByteTrackStrategy(TrackingStrategy):

    def __init__(self, image_shape, video_mode=False):

        self.tracker = ByteTrackTracker(
            video_mode=video_mode
        )

        self.image_shape = image_shape

    def update(self, detections, frame=None):

        return self.tracker.update(
            detections,
            self.image_shape
        )


def create_strategy(name, image_shape, video_mode=False):

    if name == "iou":
        return IoUStrategy()

    if name == "deepsort":
        return DeepSORTStrategy()

    if name == "bytetrack":
        return ByteTrackStrategy(
            image_shape,
            video_mode=video_mode
        )

    raise ValueError(
        f"Tracker non riconosciuto: {name}"
    )
