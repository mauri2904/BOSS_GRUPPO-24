

import configparser
import csv
from pathlib import Path


def prepare_reduced_ground_truth(sequence_dir, step):
    sequence_dir = Path(sequence_dir)

    config = configparser.ConfigParser()
    config.optionxform = str

    ini_path = sequence_dir / "seqinfo.ini"
    if not config.read(ini_path):
        raise FileNotFoundError(f"File seqinfo.ini non trovato: {ini_path}")

    original_length = int(config["Sequence"]["seqLength"])
    reduced_length = (original_length - 1) // step + 1

    reduced_name = f"{sequence_dir.name}_step{step}"
    reduced_dir = sequence_dir.parent / reduced_name

    original_gt = sequence_dir / "gt" / "gt.txt"
    reduced_gt = reduced_dir / "gt" / "gt.txt"

    reduced_gt.parent.mkdir(parents=True, exist_ok=True)

    with original_gt.open("r", encoding="utf-8-sig", newline="") as source, \
         reduced_gt.open("w", encoding="utf-8", newline="") as output:

        writer = csv.writer(output)

        for row in csv.reader(source):
            if not row:
                continue

            frame = int(row[0])

            if (frame - 1) % step != 0:
                continue

            row[0] = str((frame - 1) // step + 1)
            writer.writerow(row)

    config["Sequence"]["name"] = reduced_name
    config["Sequence"]["seqLength"] = str(reduced_length)


    with (reduced_dir / "seqinfo.ini").open("w", encoding="utf-8") as output:
        config.write(output)

    return reduced_dir


def renumber_tracker_results(mot_output, reduced_dir, step):
    mot_output = Path(mot_output)
    reduced_dir = Path(reduced_dir)

    reduced_output = mot_output.with_name(f"{reduced_dir.name}.txt")

    with mot_output.open("r", encoding="utf-8-sig", newline="") as source, \
         reduced_output.open("w", encoding="utf-8", newline="") as output:

        writer = csv.writer(output)

        for row in csv.reader(source):
            if not row:
                continue

            frame = int(row[0])

            if (frame - 1) % step != 0:
                raise ValueError(f"Frame non previsto nei risultati: {frame}")

            row[0] = str((frame - 1) // step + 1)
            writer.writerow(row)

    return reduced_output
