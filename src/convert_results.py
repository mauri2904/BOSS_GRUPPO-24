


from pathlib import Path
import csv
import csv
import json


PROJECT_DIR = Path(__file__).resolve().parent.parent


PROJECT_DIR = Path(__file__).resolve().parent.parent


def convert_results(input_path, tracker_name, sequence_name):

    input_path = Path(input_path)
def convert_results(input_path, tracker_name, sequence_name):

    input_path = Path(input_path)

    output_dir = PROJECT_DIR / "results" / tracker_name
    output_dir.mkdir(parents=True, exist_ok=True)
    output_dir = PROJECT_DIR / "results" / tracker_name
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / f"{sequence_name}.txt"
    output_path = output_dir / f"{sequence_name}.txt"

    with input_path.open("r", encoding="utf-8") as input_file, \
         output_path.open("w", encoding="utf-8", newline="") as output_file:
    with input_path.open("r", encoding="utf-8") as input_file, \
         output_path.open("w", encoding="utf-8", newline="") as output_file:

        writer = csv.writer(output_file)
        writer = csv.writer(output_file)

        for line in input_file:
        for line in input_file:

            if not line.strip():
                continue
            if not line.strip():
                continue

            frame_data = json.loads(line)
            frame_data = json.loads(line)

            frame = int(frame_data["frame_idx"]) + 1
            frame = int(frame_data["frame_idx"]) + 1

            for detection in frame_data["detections"]:
            for detection in frame_data["detections"]:

                x1, y1, x2, y2 = map(
                    float, detection["bbox_xyxy"]
                )
                x1, y1, x2, y2 = map(
                    float, detection["bbox_xyxy"]
                )

                width = x2 - x1
                height = y2 - y1
                width = x2 - x1
                height = y2 - y1

                if width <= 0 or height <= 0:
                    continue
                if width <= 0 or height <= 0:
                    continue

                writer.writerow([
                    frame,
                    int(detection["track_id"]),
                    x1,
                    y1,
                    width,
                    height,
                    float(detection["score"]),
                    -1,
                    -1,
                    -1
                ])
                writer.writerow([
                    frame,
                    int(detection["track_id"]),
                    x1,
                    y1,
                    width,
                    height,
                    float(detection["score"]),
                    -1,
                    -1,
                    -1
                ])

    return output_path
