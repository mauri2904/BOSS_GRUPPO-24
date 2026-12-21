

from tracking_strategy import TrackingStrategy


class TrackerDecorator(TrackingStrategy):

    def __init__(self, tracker):
        self.tracker = tracker

    def update(self, detections, frame=None):
        return self.tracker.update(
            detections,
            frame=frame
        )
