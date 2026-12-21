
import json
import re
from datetime import datetime
from pathlib import Path
from time import perf_counter

import cv2
from ultralytics import YOLO

from main import add_decorators
from tracking_strategies import create_strategy
from tracking_context import TrackingContext
from tracking_observers import (
    BossOutputObserver,
    TrackingStatisticsObserver,
    TrackingStabilityObserver,
)


PROJECT_DIR = Path(__file__).resolve().parent.parent


def run_video(
    source,
    tracker_name="bytetrack",
    decorators=(),
    collect_metrics=False
):
    """
    Esegue YOLOv8n e tracking BOSS
    su file video oppure webcam.
    """

    cap = cv2.VideoCapture(source)

    if not cap.isOpened():
        cap.release()
        raise RuntimeError(
            f"Impossibile aprire la sorgente: {source}"
        )

    window_title = (
        "BOSS Gruppo 24 - Tracking (Q per uscire)"
    )

    try:
        ok, frame = cap.read()

        if not ok:
            raise RuntimeError(
                "La sorgente non contiene frame leggibili."
            )

        height, width = frame.shape[:2]

        fps = cap.get(cv2.CAP_PROP_FPS)

        if not fps or fps <= 0 or fps > 240:
            fps = 30.0

        source_id = (
            f"webcam_{source}"
            if isinstance(source, int)
            else Path(source).stem
        )

        safe_source_id = re.sub(
            r"[^A-Za-z0-9_-]",
            "_",
            source_id
        )

        run_name = (
            f"{safe_source_id}_{tracker_name}_"
            f"{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        )

        # STRATEGY
        tracker = create_strategy(
            tracker_name,
            (height, width),
            video_mode=True
        )

        # DECORATOR
        tracker = add_decorators(
            tracker,
            set(decorators),
            (height, width)
        )

        # TRACKING CONTEXT
        context = TrackingContext(tracker)

        # MODELLO YOLOV8N
        weights = PROJECT_DIR / "yolov8n.pt"

        detector = YOLO(
            str(weights)
            if weights.is_file()
            else "yolov8n.pt"
        )

        # CARTELLA RISULTATI BOSS
        output_dir = (
            PROJECT_DIR
            / "boss_results"
            / run_name
        )

        output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        output_path = output_dir / "tracking.jsonl"

        # OBSERVER OPZIONALI
        stats = (
            TrackingStatisticsObserver()
            if collect_metrics
            else None
        )

        stability = (
            TrackingStabilityObserver()
            if collect_metrics
            else None
        )

        if collect_metrics:
            context.subscribe(stats)
            context.subscribe(stability)

        frame_idx = 0
        start = perf_counter()

        with output_path.open(
            "w",
            encoding="utf-8"
        ) as output_file:

            # OUTPUT OBSERVER SEMPRE ATTIVO
            output_observer = BossOutputObserver(
                output_file
            )

            context.subscribe(output_observer)

            while ok:

                # RILEVAMENTO YOLO
                prediction = detector.predict(
                    source=frame,
                    classes=[0],
                    conf=(
                        0.10
                        if tracker_name == "bytetrack"
                        else 0.25
                    ),
                    iou=0.7,
                    verbose=False
                )[0]

                detections = []

                for box in prediction.boxes:
                    detections.append({
                        "bbox_xyxy": [
                            float(v)
                            for v in box.xyxy[0].tolist()
                        ],
                        "cls": "person",
                        "score": float(
                            box.conf.item()
                        )
                    })

                # FORMATO BOSS
                if isinstance(source, int):
                    ts_ms = (
                        perf_counter() - start
                    ) * 1000
                else:
                    ts_ms = frame_idx / fps * 1000

                frame_data = {
                    "schema": "boss.perception/0.1",
                    "source_id": source_id,
                    "frame_idx": frame_idx,
                    "ts_ms": round(ts_ms, 2),
                    "models": {
                        "det": "yolov8n"
                    },
                    "detections": detections
                }

                # TRACKING DIRETTO TRAMITE CONTEXT
                tracked = context.update(
                    detections,
                    frame=frame,
                    frame_data=frame_data
                )

                # VISUALIZZAZIONE
                preview = frame.copy()

                for detection in tracked:

                    x1, y1, x2, y2 = map(
                        int,
                        detection["bbox_xyxy"]
                    )

                    track_id = detection.get(
                        "track_id",
                        "?"
                    )

                    cv2.rectangle(
                        preview,
                        (x1, y1),
                        (x2, y2),
                        (60, 211, 170),
                        2
                    )

                    cv2.putText(
                        preview,
                        f"ID {track_id}",
                        (x1, max(20, y1 - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (60, 211, 170),
                        2
                    )

                cv2.putText(
                    preview,
                    (
                        f"BOSS 24 | {tracker_name.upper()} "
                        "| Q: esci"
                    ),
                    (15, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 255),
                    2
                )

                cv2.imshow(
                    window_title,
                    preview
                )

                # USCITA CON Q / ESC
                key = cv2.waitKey(1) & 0xFF

                if key in (ord("q"), 27):
                    break

                try:
                    visible = cv2.getWindowProperty(
                        window_title,
                        cv2.WND_PROP_VISIBLE
                    )

                    if visible < 1:
                        break

                except cv2.error:
                    break

                frame_idx += 1
                ok, frame = cap.read()

                if not ok and isinstance(source, int):
                    raise RuntimeError(
                        f"Acquisizione interrotta "
                        f"dalla webcam {source}"
                    )

            context.unsubscribe(output_observer)

            if collect_metrics:
                context.unsubscribe(stats)
                context.unsubscribe(stability)

        # SALVATAGGIO METRICHE OPZIONALI
        if collect_metrics:

            elapsed_seconds = perf_counter() - start

            report = {
                "source": source_id,
                "tracker": tracker_name,
                "decorators": list(decorators),
                "timing": stats.summary(
                    elapsed_seconds
                ),
                "stability": stability.summary(
                    frame_step=1,
                    source_fps=fps
                )
            }

            metrics_dir = (
                PROJECT_DIR
                / "metrics"
                / "stability"
                / run_name
            )

            metrics_dir.mkdir(
                parents=True,
                exist_ok=True
            )

            metrics_path = (
                metrics_dir / "tracking.json"
            )

            metrics_path.write_text(
                json.dumps(
                    report,
                    indent=2,
                    ensure_ascii=False
                ),
                encoding="utf-8"
            )

            print(
                f"Frame elaborati: "
                f"{stats.processed_frames}"
            )

            print(
                f"Metriche: {metrics_path}"
            )

            print(
                "FPS pipeline: "
                f"{report['timing']['pipeline_fps']}"
            )

        else:
            print(
                "Metriche disattivate: "
                "nessun report statistico generato."
            )

        # OUTPUT BOSS
        print(
            f"Risultati BOSS: {output_path}"
        )

    finally:
        cap.release()
        cv2.destroyAllWindows()
