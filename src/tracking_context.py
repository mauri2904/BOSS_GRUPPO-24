

from time import perf_counter
from tracking_observers import TrackingEvent


class TrackingContext:

    def __init__(self, strategy):
        self.strategy = strategy
        self.observers = []

    def set_strategy(self, strategy):
        self.strategy = strategy

    def subscribe(self, observer):
        if observer not in self.observers:
            self.observers.append(observer)

    def unsubscribe(self, observer):
        if observer in self.observers:
            self.observers.remove(observer)

    def notify(self, event):
        for observer in self.observers:
            observer.update(event)

    def update(self, detections, frame=None, frame_data=None):

        start = perf_counter()

        tracked = self.strategy.update(
            detections,
            frame=frame
        )

        tracking_seconds = perf_counter() - start

        if frame_data is not None:

            updated_frame_data = frame_data.copy()
            updated_frame_data["detections"] = tracked

            event = TrackingEvent(
                frame_idx=int(frame_data["frame_idx"]),
                frame_data=updated_frame_data,
                detections=tracked,
                tracking_seconds=tracking_seconds
            )

            self.notify(event)

        return tracked
