
from .tracker_decorator import TrackerDecorator


class ClassVotingDecorator(TrackerDecorator):

    def __init__(self, tracker):
        super().__init__(tracker)
        self.class_history = {}

    def update(self, detections, *args, **kwargs):

        results = self.tracker.update(detections, *args, **kwargs)

        corrected = []

        for detection in results:

            track_id = detection["track_id"]
            current_class = detection["cls"]

            history = self.class_history.get(track_id, [])

            history.append(current_class)

            history = history[-5:]

            self.class_history[track_id] = history

            voted_class = max(history, key=history.count)

            new_detection = detection.copy()
            new_detection["cls"] = voted_class

            corrected.append(new_detection)

        return corrected
