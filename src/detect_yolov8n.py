
import argparse
import configparser
import json
from pathlib import Path

import cv2
from ultralytics import YOLO


def generate_yolov8n_detections(sequence_dir, limit=None):

    sequence_dir = Path(sequence_dir)

    config = configparser.ConfigParser()

    if not config.read(sequence_dir / "seqinfo.ini"):
        raise FileNotFoundError(
            "File seqinfo.ini non trovato"
        )

    fps = int(config["Sequence"]["frameRate"])
    num_frames = int(config["Sequence"]["seqLength"])

    if fps <= 0:
        raise ValueError("Frame rate non valido")

    if limit is not None:
        if limit <= 0:
            raise ValueError("Il limite deve essere positivo")

        num_frames = min(num_frames, limit)

    model = YOLO("yolov8n.pt")

    output_path = sequence_dir / "detections_yolov8n.jsonl"

    with output_path.open("w", encoding="utf-8") as output_file:

        for frame_idx in range(num_frames):

            image_path = (
                sequence_dir
                / "img1"
                / f"{frame_idx + 1:06d}.jpg"
            )

            frame = cv2.imread(str(image_path))

            if frame is None:
                raise FileNotFoundError(
                    f"Immagine non trovata: {image_path}"
                )

            results = model.predict(
                source=frame,
                classes=[0],
                conf=0.25,
                verbose=False
            )

            detections = []

            for box in results[0].boxes:

                detections.append({
                    "bbox_xyxy": [
                        float(x) for x in box.xyxy[0].tolist()
                    ],
                    "cls": "person",
                    "score": float(box.conf.item())
                })

            frame_data = {
                "schema": "boss.perception/0.1",
                "source_id": sequence_dir.name,
                "frame_idx": frame_idx,
                "ts_ms": round(frame_idx / fps * 1000, 2),
                "models": {"det": "yolov8n"},
                "detections": detections
            }

            output_file.write(
                json.dumps(frame_data) + "\n"
            )

    print("YOLOv8n detection completed!")
    print("File created:", output_path)

    return output_path


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "sequence_dir",
        type=Path
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None
    )

    args = parser.parse_args()

    generate_yolov8n_detections(
        args.sequence_dir,
        limit=args.limit
    )


if __name__ == "__main__":
    main()
