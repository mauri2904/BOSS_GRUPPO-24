
from pathlib import Path

import torch
from deep_sort_realtime.deepsort_tracker import DeepSort



WEIGHTS_PATH = (
    Path(__file__).resolve().parent
    / "weights"
    / "mobilenetv2_bottleneck_wts_modern.pt"
)


class DeepSORTTracker:

    def __init__(self):


        if not torch.cuda.is_available():
            torch.set_num_threads(4)


        if not WEIGHTS_PATH.is_file():
            raise FileNotFoundError(
                f"Pesi DeepSORT non trovati: {WEIGHTS_PATH}"
            )

        # Inizializzazione DeepSORT
        self.tracker = DeepSort(
            max_age=30,
            n_init=3,
            nms_max_overlap=1.0,
            max_cosine_distance=0.4,
            max_iou_distance=0.7,
            embedder="mobilenet",
            embedder_gpu=False,
            embedder_wts=str(WEIGHTS_PATH),
        )


    @torch.inference_mode()
    def update(self, detections, frame=None):

        # DeepSORT richiede l'immagine del frame
        # per estrarre le caratteristiche visive.
        if frame is None:
            raise ValueError(
                "DeepSORT richiede l'immagine del frame."
            )

        original_detections = []
        boss_detections = []

        height, width = frame.shape[:2]

        # Conversione delle detection BOSS
        # nel formato richiesto da DeepSORT.
        for detection in detections:

            bbox = detection["bbox_xyxy"]

            x1, y1, x2, y2 = map(float, bbox)

            box_width = x2 - x1
            box_height = y2 - y1

            # Escludiamo bounding box non valide.
            if box_width <= 0 or box_height <= 0:
                continue

            # Escludiamo bounding box completamente
            # esterne all'immagine.
            if (
                x2 <= 0
                or y2 <= 0
                or x1 >= width
                or y1 >= height
            ):
                continue

            # Formato DeepSORT
            original_detections.append(
                (
                    [x1, y1, box_width, box_height],
                    float(detection["score"]),
                    detection["cls"],
                )
            )

            # Conserviamo il rilevamento originale
            # per restituire i risultati in formato BOSS.
            boss_detections.append(
                detection.copy()
            )

        # Esecuzione del tracking
        # MobileNet estrae le caratteristiche visive,
        # DeepSORT associa le detection alle tracce.
        tracks = self.tracker.update_tracks(
            original_detections,
            frame=frame,
            others=boss_detections,
        )

        tracked_detections = []

        for track in tracks:

            # Consideriamo solo le tracce confermate.
            if not track.is_confirmed():
                continue

            # Escludiamo le tracce non aggiornate
            # nel frame corrente.
            if track.time_since_update != 0:
                continue

            # Recuperiamo il rilevamento originale BOSS.
            boss_detection = (
                track.get_det_supplementary()
            )

            if boss_detection is None:
                continue

            # Aggiungiamo l'identificativo DeepSORT.
            result = boss_detection.copy()

            result["track_id"] = int(
                track.track_id
            )

            tracked_detections.append(result)

        return tracked_detections
