
import argparse
import configparser
import json
import traceback
from pathlib import Path
from time import perf_counter

from tracking_strategies import create_strategy
from detection_adapters import create_detection_adapter
from tracking_context import TrackingContext
from tracking_observers import (
    BossOutputObserver,
    TrackingStatisticsObserver,
    TrackingStabilityObserver,
)
from decorators.border_decorator import BorderDecorator
from decorators.smoothing_decorator import SmoothingDecorator
from decorators.class_voting_decorator import ClassVotingDecorator
from convert_results import convert_results
from evaluation_template import (
    FullRateEvaluation,
    ReducedRateEvaluation,
)


PROJECT_DIR = Path(__file__).resolve().parent.parent
FRAME_STEPS = (1, 2, 4, 8)


def add_decorators(tracker, selected, image_shape):
    if "vote" in selected:
        tracker = ClassVotingDecorator(tracker)

    if "smoothing" in selected:
        tracker = SmoothingDecorator(tracker, alpha=0.5)

    if "border" in selected:
        tracker = BorderDecorator(tracker, image_shape)

    return tracker


def launch_gui():
    """Avvia BOSS e termina dopo il lavoro richiesto."""
    from tkinter import messagebox
    from gui import BossGUI

    print("[BOSS 24] Apertura interfaccia grafica...")
    app = BossGUI()

    try:
        app.mainloop()
        config = app.result

        if config is None:
            return

        if config["mode"] == "mot17":

            steps = sorted(set(map(int, config["frame_steps"])))

            if not steps or any(
                step not in FRAME_STEPS for step in steps
            ):
                raise ValueError(
                    "Seleziona almeno un frame step valido."
                )

            plots_requested = bool(
                config.get("generate_plots", False)
            )
            collect_metrics = bool(config["collect_metrics"])
            evaluate_requested = bool(config["evaluate"])

            # I grafici dipendono SOLO dalle metriche
            # di stabilità e tempi, NON da TrackEval.
            if plots_requested and not collect_metrics:
                raise ValueError(
                    "Per generare i grafici devi attivare "
                    "le metriche di stabilità e tempi."
                )

            graphs = None

            # Esegue tutti i frame step selezionati.
            for index, step in enumerate(steps, start=1):

                print(
                    f"[BOSS 24] Esperimento {index}/{len(steps)} "
                    f"- frame step {step}"
                )

                args = argparse.Namespace(
                    sequence_dir=Path(config["sequence_dir"]),
                    tracker=config["trackers"],
                    decorators=config["decorators"],
                    frame_step=step,
                    collect_metrics=collect_metrics,
                    evaluate=evaluate_requested,

                    # Sorgente predefinita della GUI.
                    input_source="mot17",
                    detections_file=None,

                    # Grafici solo al termine
                    # dell'ultimo esperimento.
                    generate_plots=(
                        plots_requested
                        and index == len(steps)
                    ),
                )

                step_graphs = run_mot17(args)

                if args.generate_plots:
                    graphs = step_graphs

            sequence_name = Path(config["sequence_dir"]).name

            message = (
                f"Benchmark completato per {sequence_name}.\n\n"
                f"Frame step eseguiti: "
                f"{', '.join(map(str, steps))}.\n"
                f"Risultati: {PROJECT_DIR / 'boss_results'}"
            )

            if collect_metrics or evaluate_requested:
                message += (
                    f"\nMetriche: {PROJECT_DIR / 'metrics'}"
                )

            if plots_requested:

                selected = set(config["decorators"])

                variant = "_".join(
                    item
                    for item in ("vote", "smoothing", "border")
                    if item in selected
                ) or "senza_decorator"

                output_dir = (
                    PROJECT_DIR
                    / "plots"
                    / sequence_name
                    / variant
                )

                if graphs:
                    message += (
                        f"\n\nGrafici generati: {len(graphs)}"
                        f"\nCartella: {output_dir}"
                    )
                else:
                    message += (
                        "\n\nNessun grafico generato. "
                        "Controlla i dati disponibili "
                        "per questa sequenza."
                    )
            else:
                message += (
                    "\n\nGenerazione grafici non richiesta."
                )

            print("[BOSS 24] Benchmark completato.")

            messagebox.showinfo(
                "Benchmark completato",
                message,
                parent=app
            )

        else:
            from video_tracking import run_video

            run_video(
                source=config["source"],
                tracker_name=config["tracker"],
                decorators=config["decorators"],
                collect_metrics=bool(
                    config["collect_metrics"]
                ),
            )

            print("[BOSS 24] Tracking terminato.")

            messagebox.showinfo(
                "Tracking terminato",
                "Elaborazione conclusa. "
                "La finestra BOSS verrà chiusa.",
                parent=app
            )

    except KeyboardInterrupt:
        print("[BOSS 24] Elaborazione interrotta.")

    except Exception as error:
        traceback.print_exc()

        messagebox.showerror(
            "Errore BOSS",
            str(error),
            parent=app
        )

    finally:
        # Non riapre la GUI automaticamente.
        try:
            if app.winfo_exists():
                app.destroy()
        except Exception:
            pass


def run_mot17(args):

    sequence_dir = Path(args.sequence_dir)

    if not sequence_dir.is_absolute():
        sequence_dir = PROJECT_DIR / sequence_dir

    if not sequence_dir.is_dir():
        raise FileNotFoundError(
            f"Cartella MOT17 non trovata: {sequence_dir}"
        )

    frame_step = int(args.frame_step)

    if frame_step not in FRAME_STEPS:
        raise ValueError(
            "Frame step ammessi: 1, 2, 4, 8."
        )

    collect_metrics = bool(
        getattr(args, "collect_metrics", True)
    )

    evaluate_requested = bool(
        getattr(args, "evaluate", False)
    )

    ini_path = sequence_dir / "seqinfo.ini"
    ini = configparser.ConfigParser()

    if not ini.read(ini_path):
        raise FileNotFoundError(
            f"File seqinfo.ini non trovato: {ini_path}"
        )

    height = int(ini["Sequence"]["imHeight"])
    width = int(ini["Sequence"]["imWidth"])
    seq_length = int(ini["Sequence"]["seqLength"])
    source_fps = float(ini["Sequence"]["frameRate"])
    image_shape = (height, width)

    # ADAPTER PATTERN
    # Seleziona la sorgente dei rilevamenti.
    source_name = getattr(
        args, "input_source", "mot17"
    )

    detections_file = getattr(
        args, "detections_file", None
    )

    # Crea l'Adapter corrispondente alla sorgente.
    input_adapter = create_detection_adapter(
        source_name,
        sequence_dir,
        detections_file=detections_file
    )

    # Ottiene il percorso del file BOSS.
    input_path = input_adapter.get_input_path()

    tracker_names = list(dict.fromkeys(args.tracker))

    if not tracker_names:
        raise ValueError(
            "Seleziona almeno un tracker."
        )

    selected = set(args.decorators)
    run_names = []
    mot_outputs = []

    for name in tracker_names:

        # STRATEGY PATTERN
        tracker = create_strategy(
            name, image_shape
        )

        # DECORATOR PATTERN
        tracker = add_decorators(
            tracker, selected, image_shape
        )

        # CONTEXT
        context = TrackingContext(tracker)

        suffix = "_".join(
            item
            for item in ("vote", "smoothing", "border")
            if item in selected
        )

        run_name = (
            name if not suffix
            else f"{name}_{suffix}"
        )

        if frame_step != 1:
            run_name += f"_step{frame_step}"

        # Distingue i risultati delle diverse sorgenti.
        if source_name != "mot17":
            run_name += f"_src_{source_name}"

        run_names.append(run_name)

        # OUTPUT BOSS
        boss_dir = (
            PROJECT_DIR
            / "boss_results"
            / run_name
        )

        boss_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        boss_output = (
            boss_dir / f"{sequence_dir.name}.jsonl"
        )

        # OBSERVER OPZIONALI
        stats = (
            TrackingStatisticsObserver()
            if collect_metrics else None
        )

        stability = (
            TrackingStabilityObserver()
            if collect_metrics else None
        )

        seen_frames = set()
        processed_frames = 0

        start = perf_counter()

        # TRACKING
        with (
            input_path.open(
                "r",
                encoding="utf-8"
            ) as source,
            boss_output.open(
                "w",
                encoding="utf-8"
            ) as output_file,
        ):

            output_observer = BossOutputObserver(
                output_file
            )
            context.subscribe(output_observer)

            if collect_metrics:
                context.subscribe(stats)
                context.subscribe(stability)

            for line in source:

                if not line.strip():
                    continue

                frame_data = json.loads(line)

                frame_idx = int(
                    frame_data["frame_idx"]
                )

                if (
                    frame_idx < 0
                    or frame_idx >= seq_length
                    or frame_idx in seen_frames
                ):
                    raise ValueError(
                        "frame_idx non valido o duplicato: "
                        f"{frame_idx}"
                    )

                seen_frames.add(frame_idx)

                # Selezione indipendente dei frame step.
                if frame_idx % frame_step != 0:
                    continue

                # TRACKING DEL FRAME
                # DeepSORT richiede anche l'immagine originale.
                frame = None

                if name == "deepsort":
                    import cv2

                    image_path = (
                        sequence_dir
                        / "img1"
                        / f"{frame_idx + 1:06d}.jpg"
                    )

                    frame = cv2.imread(str(image_path))

                    if frame is None:
                        raise FileNotFoundError(
                            f"Immagine mancante: {image_path}"
                        )

                context.update(
                    frame_data["detections"],
                    frame=frame,
                    frame_data=frame_data,
                )

                processed_frames += 1

            context.unsubscribe(output_observer)

            if collect_metrics:
                context.unsubscribe(stats)
                context.unsubscribe(stability)

        elapsed_seconds = perf_counter() - start

        expected_frames = (
            (seq_length - 1) // frame_step + 1
        )

        # CONTROLLI TRACKEVAL
        if evaluate_requested:

            if len(seen_frames) != seq_length:
                raise ValueError(
                    f"Frame letti: {len(seen_frames)}, "
                    f"previsti: {seq_length}"
                )

            if processed_frames != expected_frames:
                raise ValueError(
                    f"Frame elaborati: {processed_frames}, "
                    f"attesi: {expected_frames}"
                )

        # METRICHE DI STABILITÀ E TEMPI
        if collect_metrics:

            report = {
                "sequence": sequence_dir.name,
                "run_name": run_name,
                "frame_step": frame_step,
                "timing": stats.summary(
                    elapsed_seconds
                ),
                "stability": stability.summary(
                    frame_step,
                    source_fps
                ),
            }

            report_dir = (
                PROJECT_DIR
                / "metrics"
                / "stability"
                / run_name
            )

            report_dir.mkdir(
                parents=True,
                exist_ok=True
            )

            report_path = (
                report_dir
                / f"{sequence_dir.name}.json"
            )

            report_path.write_text(
                json.dumps(
                    report,
                    indent=2,
                    ensure_ascii=False
                ),
                encoding="utf-8",
            )

            print(
                f"[BOSS 24] Metriche salvate in: "
                f"{report_path}"
            )

            print(
                "[BOSS 24] Tempo medio tracking: "
                f"{report['timing']['average_tracking_ms_per_frame']} "
                "ms/frame"
            )

            print(
                "[BOSS 24] FPS pipeline: "
                f"{report['timing']['pipeline_fps']}"
            )

        # CONVERSIONE BOSS -> MOTCHALLENGE
        mot_output = convert_results(
            boss_output,
            run_name,
            sequence_dir.name
        )

        mot_outputs.append(mot_output)

        print(
            f"[BOSS 24] {run_name}: "
            f"{processed_frames} frame. "
            f"Risultati: {mot_output}"
        )

    # TEMPLATE METHOD: VALUTAZIONE FULL / REDUCED
    if evaluate_requested:

        if frame_step == 1:
            evaluation = FullRateEvaluation()
        else:
            evaluation = ReducedRateEvaluation(
                frame_step
            )

        # Associa ogni esperimento al file dei risultati.
        results = dict(zip(run_names, mot_outputs))

        # Esegue la procedura comune di valutazione.
        evaluation.run(
            sequence_dir,
            results
        )

    # GRAFICI AUTOMATICI
    # Disponibili SOLO con metriche di stabilità e tempi.
    if (
        collect_metrics
        and getattr(args, "generate_plots", False)
    ):
        from plot_results import generate_plots

        return generate_plots(
            project_dir=PROJECT_DIR,
            sequence_name=sequence_dir.name,
            source_fps=source_fps,
            decorators=selected,
        )

    return None


def main():
    parser = argparse.ArgumentParser(
        description="BOSS Gruppo 24 - Tracking e valutazione"
    )

    parser.add_argument(
        "sequence_dir",
        nargs="?",
        type=Path,
        default=None,
        help="Cartella MOT17; se assente apre la GUI",
    )

    # ADAPTER PATTERN
    # Sorgente dei rilevamenti.
    parser.add_argument(
        "--input-source",
        choices=["mot17", "yolo", "boss"],
        default="mot17",
        help="Sorgente dei rilevamenti"
    )

    parser.add_argument(
        "--detections-file",
        type=Path,
        default=None,
        help="File JSONL da usare con --input-source boss"
    )

    # STRATEGY PATTERN
    parser.add_argument(
        "--tracker",
        nargs="+",
        choices=["iou", "deepsort", "bytetrack"],
        default=["iou", "deepsort", "bytetrack"],
    )

    # DECORATOR PATTERN
    parser.add_argument(
        "--decorators",
        nargs="*",
        choices=["vote", "smoothing", "border"],
        default=[],
    )

    parser.add_argument(
        "--evaluate",
        action="store_true"
    )

    parser.add_argument(
        "--frame-step",
        type=int,
        choices=FRAME_STEPS,
        default=1
    )

    parser.add_argument(
        "--no-metrics",
        action="store_true",
        help="Disattiva le metriche di stabilità e tempi",
    )

    parser.add_argument(
        "--generate-plots",
        action="store_true",
        help="Genera i grafici al termine del benchmark MOT17",
    )

    args = parser.parse_args()

    if args.sequence_dir is None:
        launch_gui()
    else:
        args.collect_metrics = not args.no_metrics
        run_mot17(args)


if __name__ == "__main__":
    main()
