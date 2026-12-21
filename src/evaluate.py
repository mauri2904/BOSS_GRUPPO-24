
from pathlib import Path
import trackeval


PROJECT_DIR = Path(__file__).resolve().parent.parent


def evaluate(sequence_dir, trackers_to_eval):

    sequence_path = Path(sequence_dir)

    if not sequence_path.is_absolute():
        sequence_path = PROJECT_DIR / sequence_path

    sequence = sequence_path.name

    results_dir = PROJECT_DIR / "results"

    if not (sequence_path / "seqinfo.ini").is_file():
        raise FileNotFoundError("File seqinfo.ini mancante")

    if not (sequence_path / "gt" / "gt.txt").is_file():
        raise FileNotFoundError("Ground Truth mancante")

    if not trackers_to_eval:
        raise ValueError("Nessun tracker da valutare")

    for tracker_name in trackers_to_eval:

        result_file = results_dir / tracker_name / f"{sequence}.txt"

        if not result_file.is_file():
            raise FileNotFoundError(
                f"Risultati del tracker mancanti: {result_file}"
            )
PROJECT_DIR = Path(__file__).resolve().parent.parent


def evaluate(sequence_dir, trackers_to_eval):

    sequence_path = Path(sequence_dir)

    if not sequence_path.is_absolute():
        sequence_path = PROJECT_DIR / sequence_path

    sequence = sequence_path.name

    results_dir = PROJECT_DIR / "results"

    if not (sequence_path / "seqinfo.ini").is_file():
        raise FileNotFoundError("File seqinfo.ini mancante")

    if not (sequence_path / "gt" / "gt.txt").is_file():
        raise FileNotFoundError("Ground Truth mancante")

    if not trackers_to_eval:
        raise ValueError("Nessun tracker da valutare")

    for tracker_name in trackers_to_eval:

        result_file = results_dir / tracker_name / f"{sequence}.txt"

        if not result_file.is_file():
            raise FileNotFoundError(
                f"Risultati del tracker mancanti: {result_file}"
            )

    eval_config = trackeval.Evaluator.get_default_eval_config()

    eval_config["USE_PARALLEL"] = False
    eval_config["PLOT_CURVES"] = False
    eval_config["OUTPUT_SUMMARY"] = True
    eval_config["OUTPUT_DETAILED"] = True
    eval_config = trackeval.Evaluator.get_default_eval_config()

    eval_config["USE_PARALLEL"] = False
    eval_config["PLOT_CURVES"] = False
    eval_config["OUTPUT_SUMMARY"] = True
    eval_config["OUTPUT_DETAILED"] = True

    dataset_config = trackeval.datasets.MotChallenge2DBox.get_default_dataset_config()
    dataset_config = trackeval.datasets.MotChallenge2DBox.get_default_dataset_config()

    dataset_config["GT_FOLDER"] = str(sequence_path.parent)
    dataset_config["TRACKERS_FOLDER"] = str(results_dir)
    dataset_config["OUTPUT_FOLDER"] = str(PROJECT_DIR / "metrics")
    dataset_config["GT_FOLDER"] = str(sequence_path.parent)
    dataset_config["TRACKERS_FOLDER"] = str(results_dir)
    dataset_config["OUTPUT_FOLDER"] = str(PROJECT_DIR / "metrics")

    dataset_config["TRACKERS_TO_EVAL"] = list(trackers_to_eval)
    dataset_config["SEQ_INFO"] = {sequence: None}
    dataset_config["TRACKERS_TO_EVAL"] = list(trackers_to_eval)
    dataset_config["SEQ_INFO"] = {sequence: None}

    dataset_config["CLASSES_TO_EVAL"] = ["pedestrian"]
    dataset_config["SKIP_SPLIT_FOL"] = True
    dataset_config["TRACKER_SUB_FOLDER"] = ""
    dataset_config["OUTPUT_SUB_FOLDER"] = sequence
    dataset_config["CLASSES_TO_EVAL"] = ["pedestrian"]
    dataset_config["SKIP_SPLIT_FOL"] = True
    dataset_config["TRACKER_SUB_FOLDER"] = ""
    dataset_config["OUTPUT_SUB_FOLDER"] = sequence

    evaluator = trackeval.Evaluator(eval_config)
    evaluator = trackeval.Evaluator(eval_config)

    dataset = trackeval.datasets.MotChallenge2DBox(dataset_config)
    dataset = trackeval.datasets.MotChallenge2DBox(dataset_config)

    metrics = [
        trackeval.metrics.HOTA(),
        trackeval.metrics.CLEAR(),
        trackeval.metrics.Identity()
    ]
    metrics = [
        trackeval.metrics.HOTA(),
        trackeval.metrics.CLEAR(),
        trackeval.metrics.Identity()
    ]

    results, messages = evaluator.evaluate([dataset], metrics)

    return results, messages
