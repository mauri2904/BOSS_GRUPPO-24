
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


TRACKERS = (
    "iou",
    "deepsort",
    "bytetrack"
)

FRAME_STEPS = (1, 2, 4, 8)

DECORATOR_ORDER = (
    "vote",
    "smoothing",
    "border"
)

# Curve da generare automaticamente.
METRICS = (
    (
        "HOTA",
        "HOTA",
        "HOTA (%)",
        "hota"
    ),
    (
        "MOTA",
        "MOTA",
        "MOTA (%)",
        "mota"
    ),
    (
        "IDF1",
        "IDF1",
        "IDF1 (%)",
        "idf1"
    ),
    (
        "tracking_fps",
        "Velocita del tracker",
        "Tracking FPS",
        "tracking_fps"
    ),
    (
        "average_tracking_ms_per_frame",
        "Tempo medio di tracking",
        "Millisecondi per frame",
        "tempo_tracking"
    ),
    (
        "pipeline_fps",
        "Velocita della pipeline",
        "Pipeline FPS",
        "pipeline_fps"
    ),
    (
        "mean_consecutive_iou",
        "IoU tra osservazioni successive",
        "IoU media",
        "iou_stabilita"
    ),
    (
        "mean_normalized_jitter",
        "Jitter geometrico normalizzato",
        "Jitter medio",
        "jitter"
    ),
    (
        "mean_relative_area_variance",
        "Varianza relativa dell'area",
        "Varianza relativa media",
        "varianza_area"
    )
)


# ==========================================
# NOMI DELLE CONFIGURAZIONI
# ==========================================

def _track_name(tracker, selected, step):

    suffix = "_".join(
        name
        for name in DECORATOR_ORDER
        if name in selected
    )

    name = (
        tracker
        if not suffix
        else f"{tracker}_{suffix}"
    )

    if step != 1:
        name += f"_step{step}"

    return name


# ==========================================
# LETTURA RISULTATI TRACKEVAL
# ==========================================

def _trackeval_summary(path):

    if not path.is_file():
        return {}

    lines = [
        line.strip()
        for line in path.read_text(
            encoding="utf-8-sig"
        ).splitlines()
        if line.strip()
    ]

    if len(lines) < 2:
        raise ValueError(
            f"Report TrackEval incompleto: {path}"
        )

    headers = lines[0].split()
    values = lines[1].split()

    if len(headers) != len(values):
        raise ValueError(
            f"Colonne non corrispondenti: {path}"
        )

    fields = dict(
        zip(headers, values)
    )

    return {
        name: float(fields[name])
        for name in ("HOTA", "MOTA", "IDF1")
        if name in fields
    }


# ==========================================
# LETTURA METRICHE DI STABILITA
# ==========================================

def _statistics(path):

    if not path.is_file():
        return {}

    data = json.loads(
        path.read_text(
            encoding="utf-8-sig"
        )
    )

    result = {}

    for category in ("timing", "stability"):

        result.update(
            data.get(category, {})
        )

    return result


# ==========================================
# GENERAZIONE AUTOMATICA DELLE CURVE
# ==========================================

def generate_plots(
    project_dir,
    sequence_name,
    source_fps,
    decorators=()
):

    root = Path(project_dir)

    source_fps = float(source_fps)

    if source_fps <= 0:
        raise ValueError(
            "Frame rate originale non valido"
        )

    selected = set(decorators)

    variant = "_".join(
        name
        for name in DECORATOR_ORDER
        if name in selected
    ) or "senza_decorator"

    # Cartella dei grafici.
    output = (
        root
        / "plots"
        / sequence_name
        / variant
    )

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    measurements = {}

    # ==================================
    # RACCOLTA DEI RISULTATI
    # ==================================

    for tracker in TRACKERS:

        for step in FRAME_STEPS:

            run_name = _track_name(
                tracker,
                selected,
                step
            )

            evaluated_sequence = (
                sequence_name
                if step == 1
                else f"{sequence_name}_step{step}"
            )

            # Risultati standard TrackEval.
            summary_path = (
                root
                / "metrics"
                / run_name
                / evaluated_sequence
                / "pedestrian_summary.txt"
            )

            # Tempi e stabilita.
            stats_path = (
                root
                / "metrics"
                / "stability"
                / run_name
                / f"{sequence_name}.json"
            )

            values = {}

            values.update(
                _trackeval_summary(
                    summary_path
                )
            )

            values.update(
                _statistics(
                    stats_path
                )
            )

            measurements[
                (tracker, step)
            ] = values

    # ==================================
    # SALVATAGGIO TABELLA CSV
    # ==================================

    csv_file = (
        output / "risultati_curve.csv"
    )

    metric_keys = [
        item[0]
        for item in METRICS
    ]

    with csv_file.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "tracker",
            "frame_step",
            "fps_campionati",
            *metric_keys
        ])

        for tracker in TRACKERS:

            for step in FRAME_STEPS:

                values = measurements[
                    (tracker, step)
                ]

                writer.writerow([
                    tracker,
                    step,
                    source_fps / step,
                    *[
                        values.get(key, "")
                        for key in metric_keys
                    ]
                ])

    # ==================================
    # CREAZIONE DEI GRAFICI
    # ==================================

    generated = []

    for key, title, ylabel, filename in METRICS:

        fig, ax = plt.subplots(
            figsize=(9.5, 5.5)
        )

        has_data = False

        for tracker in TRACKERS:

            points = []

            for step in FRAME_STEPS:

                values = measurements[
                    (tracker, step)
                ]

                value = values.get(key)

                if value is not None:

                    fps = (
                        source_fps / step
                    )

                    points.append(
                        (fps, value)
                    )

            if not points:
                continue

            points.sort(
                key=lambda pair: pair[0]
            )

            xs, ys = zip(*points)

            # Se esiste un solo risultato,
            # disegniamo soltanto il punto.
            style = (
                "o-"
                if len(points) > 1
                else "o"
            )

            ax.plot(
                xs,
                ys,
                style,
                linewidth=1.6,
                markersize=7,
                label=tracker
            )

            has_data = True

        if not has_data:

            plt.close(fig)
            continue

        # ==================================
        # CONFIGURAZIONE ASSI
        # ==================================

        ax.set_xticks(
            [
                source_fps / step
                for step in (8, 4, 2, 1)
            ],
            [
                (
                    f"{source_fps / step:g}"
                    f"\nstep {step}"
                )
                for step in (8, 4, 2, 1)
            ]
        )

        ax.set_xlabel(
            "Frame rate nominale "
            "dei frame elaborati (FPS)"
        )

        ax.set_ylabel(ylabel)

        ax.set_title(
            f"{sequence_name} - {title}\n"
            f"Configurazione: {variant}"
        )

        ax.grid(
            alpha=0.25
        )

        ax.legend()

        fig.tight_layout()

        # ==================================
        # SALVATAGGIO PNG
        # ==================================

        image_path = (
            output / f"{filename}.png"
        )

        fig.savefig(
            image_path,
            dpi=180
        )

        plt.close(fig)

        generated.append(
            image_path
        )

    print(
        f"[BOSS 24] Dati curve: {csv_file}"
    )

    print(
        f"[BOSS 24] Grafici creati: "
        f"{len(generated)}"
    )

    print(
        f"[BOSS 24] Cartella grafici: "
        f"{output}"
    )

    if not generated:

        print(
            "[BOSS 24] Nessun risultato "
            "disponibile da disegnare."
        )

    return generated
