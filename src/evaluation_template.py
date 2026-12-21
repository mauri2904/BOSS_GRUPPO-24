
from abc import ABC, abstractmethod
from pathlib import Path

from prepare_reduced_gt import (
    prepare_reduced_ground_truth,
    renumber_tracker_results,
)


class EvaluationTemplate(ABC):
    """
    Definisce la procedura comune di valutazione:
    1. Preparazione dei dati
    2. Valutazione tramite TrackEval
    """

    def run(self, sequence_dir, results):

        prepared_data = self.prepare_data(
            Path(sequence_dir),
            results
        )

        return self.evaluate(prepared_data)

    @abstractmethod
    def prepare_data(self, sequence_dir, results):
        pass

    def evaluate(self, prepared_data):

        from evaluate import evaluate as run_trackeval

        evaluation_dir, run_names = prepared_data

        return run_trackeval(
            evaluation_dir,
            run_names
        )


class FullRateEvaluation(EvaluationTemplate):

    def prepare_data(self, sequence_dir, results):

        # Utilizza il Ground Truth originale.
        return Path(sequence_dir), list(results.keys())


class ReducedRateEvaluation(EvaluationTemplate):

    def __init__(self, frame_step):

        if frame_step not in (2, 4, 8):
            raise ValueError(
                "Frame step ammessi: 2, 4, 8."
            )

        self.frame_step = frame_step

    def prepare_data(self, sequence_dir, results):

        # Genera il Ground Truth ridotto.
        evaluation_dir = prepare_reduced_ground_truth(
            Path(sequence_dir),
            self.frame_step
        )

        # Rinumera i risultati degli esperimenti.
        for mot_output in results.values():

            renumber_tracker_results(
                mot_output,
                evaluation_dir,
                self.frame_step
            )

        return evaluation_dir, list(results.keys())
