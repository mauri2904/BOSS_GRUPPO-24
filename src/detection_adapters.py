
from abc import ABC, abstractmethod
from pathlib import Path

from read_mot17 import convert_mot_to_boss


class DetectionAdapter(ABC):

    @abstractmethod
    def get_input_path(self) -> Path:
        pass


class MOT17Adapter(DetectionAdapter):

    def __init__(self, sequence_dir):
        self.sequence_dir = Path(sequence_dir)

    def get_input_path(self) -> Path:
        return Path(
            convert_mot_to_boss(self.sequence_dir)
        )


class YOLOAdapter(DetectionAdapter):

    def __init__(self, sequence_dir, limit=None):
        self.sequence_dir = Path(sequence_dir)
        self.limit = limit

    def get_input_path(self) -> Path:
        from detect_yolov8n import generate_yolov8n_detections

        return Path(
            generate_yolov8n_detections(
                self.sequence_dir,
                limit=self.limit
            )
        )


class BOSSAdapter(DetectionAdapter):

    def __init__(self, input_path):
        self.input_path = Path(input_path)

    def get_input_path(self) -> Path:
        if not self.input_path.is_file():
            raise FileNotFoundError(
                f"File BOSS non trovato: {self.input_path}"
            )

        return self.input_path


def create_detection_adapter(
    source,
    sequence_dir,
    detections_file=None
):

    if source == "mot17":
        return MOT17Adapter(sequence_dir)

    if source == "yolo":
        return YOLOAdapter(sequence_dir)

    if source == "boss":
        if detections_file is None:
            raise ValueError(
                "Specificare --detections-file "
                "per la sorgente BOSS"
            )

        return BOSSAdapter(detections_file)

    raise ValueError(
        f"Sorgente non riconosciuta: {source}"
    )
