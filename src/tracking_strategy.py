
from abc import ABC, abstractmethod


class TrackingStrategy(ABC):

    @abstractmethod
    def update(self, detections, frame=None):
        """
        Esegue il tracking delle detection di un frame.

        Restituisce una lista di detection BOSS
        contenenti il campo track_id.
        """
        pass
