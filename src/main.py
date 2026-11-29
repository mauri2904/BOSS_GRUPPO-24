

import argparse
import configparser
import json
from pathlib import Path

from trackers.iou_tracker import IoUTracker
from trackers.deepsort_tracker import DeepSORTTracker
from trackers.bytetrack_tracker import ByteTrackTracker

from decorators.border_decorator import BorderDecorator
from decorators.smoothing_decorator import SmoothingDecorator
from decorators.class_voting_decorator import ClassVotingDecorator

from read_mot17 import convert_mot_to_boss
from convert_results import convert_results


PROJECT_DIR = Path(__file__).resolve().parent.parent


def create_tracker(name):

    if name == "iou":
        return IoUTracker()

    if name == "deepsort":
        return DeepSORTTracker()

    if name == "bytetrack":
        return ByteTrackTracker()

    raise ValueError(f"Tracker non riconosciuto: {name}")


def add_decorators(tracker, selected, image_shape):

    if "vote" in selected:
        tracker = ClassVotingDecorator(tracker)

    if "smoothing" in selected:
        tracker = SmoothingDecorator(tracker, alpha=0.5)

    if "border" in selected:
        tracker = BorderDecorator(tracker, image_shape)

    return tracker


def main():

    parser = argparse.ArgumentParser(
        description="Tracking BOSS su una sequenza MOT17"
    )

    parser.add_argument(
        "sequence_dir",
        type=Path,
        help="Cartella della sequenza MOT17"
    )

    parser.add_argument(
        "--tracker",
        nargs="+",
        choices=["iou", "deepsort", "bytetrack"],
        default=["iou", "deepsort", "bytetrack"]
    )

    parser.add_argument(
        "--decorators",
        nargs="*",
        choices=["vote", "smoothing", "border"],
        default=[]
    )

    parser.add_argument(
        "--evaluate",
        action="store_true"
    )

    args = parser.parse_args()

    sequence_dir = args.sequence_dir

    if not sequence_dir.is_absolute():
        sequence_dir = PROJECT_DIR / sequence_dir

    if not sequence_dir.is_dir():
        raise FileNotFoundError(
            f"Cartella MOT17 non trovata: {sequence_dir}"
        )

    ini_path = sequence_dir / "seqinfo.ini"

    config = configparser.ConfigParser()

    if not config.read(ini_path):
        raise FileNotFoundError(
            f"File seqinfo.ini non trovato: {ini_path}"
        )

    height = int(config["Sequence"]["imHeight"])
    width = int(config["Sequence"]["imWidth"])
    seq_length = int(config["Sequence"]["seqLength"])

    image_shape = (height, width)

    # Convertiamo i rilevamenti MOT17 in BOSS
    input_path = convert_mot_to_boss(sequence_dir)

    tracker_names = list(dict.fromkeys(args.tracker))
    selected = set(args.decorators)

    run_names = []

    for name in tracker_names:

        tracker = create_tracker(name)

        tracker = add_decorators(
            tracker, selected, image_shape
        )

        suffix = "_".join(
            item for item in ("vote", "smoothing", "border")
            if item in selected
        )

        run_name = name if not suffix else f"{name}_{suffix}"

        run_names.append(run_name)

        boss_dir = PROJECT_DIR / "boss_results" / run_name
        boss_dir.mkdir(parents=True, exist_ok=True)

        boss_output = boss_dir / f"{sequence_dir.name}.jsonl"

        seen_frames = set()

        with input_path.open("r", encoding="utf-8") as source, \
             boss_output.open("w", encoding="utf-8") as output_file:

            for line in source:

                if not line.strip():
                    continue

                frame_data = json.loads(line)

                frame_idx = int(frame_data["frame_idx"])

                if (
                    frame_idx < 0
                    or frame_idx >= seq_length
                    or frame_idx in seen_frames
                ):
                    raise ValueError(
                        f"frame_idx non valido o duplicato: {frame_idx}"
                    )

                seen_frames.add(frame_idx)

                detections = frame_data["detections"]

                if name == "iou":

                    tracked = tracker.update(detections)

                elif name == "bytetrack":

                    tracked = tracker.update(
                        detections, image_shape
                    )

                else:

                    import cv2

                    image_path = (
                        sequence_dir / "img1" /
                        f"{frame_idx + 1:06d}.jpg"
                    )

                    frame = cv2.imread(str(image_path))

                    if frame is None:
                        raise FileNotFoundError(
                            f"Immagine mancante: {image_path}"
                        )

                    tracked = tracker.update(
                        detections, frame
                    )

                frame_data["detections"] = tracked

                output_file.write(
                    json.dumps(frame_data, ensure_ascii=False) + "\n"
                )

        if args.evaluate and len(seen_frames) != seq_length:
            raise ValueError(
                f"Valutazione non eseguita: "
                f"{len(seen_frames)} frame su {seq_length} previsti"
            )

        # Convertiamo i risultati BOSS in MOTChallenge
        mot_output = convert_results(
            boss_output,
            run_name,
            sequence_dir.name
        )

        print(f"{run_name}: elaborati {len(seen_frames)} frame")
        print(f"Risultati BOSS: {boss_output}")
        print(f"Risultati MOTChallenge: {mot_output}")

    if args.evaluate:

        from evaluate import evaluate

        evaluate(sequence_dir, run_names)


if __name__ == "__main__":
    main()


