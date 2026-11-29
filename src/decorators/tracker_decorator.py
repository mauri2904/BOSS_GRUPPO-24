
class TrackerDecorator:

    def __init__(self, tracker):
        self.tracker = tracker

    def update(self, detections, *args, **kwargs):
        return self.tracker.update(detections, *args, **kwargs)
