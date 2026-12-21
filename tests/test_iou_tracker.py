
import unittest

from tracking_strategies import create_strategy
from tracking_context import TrackingContext

from decorators.smoothing_decorator import SmoothingDecorator
from decorators.class_voting_decorator import ClassVotingDecorator
from decorators.border_decorator import BorderDecorator


IMAGE_SHAPE = (480, 640)


def make_detection(bbox, cls="person", score=0.95):

    return {
        "bbox_xyxy": list(bbox),
        "cls": cls,
        "score": score
    }


class TestIoUTracker(unittest.TestCase):



    def create_context(self):

        strategy = create_strategy(
            "iou",
            IMAGE_SHAPE
        )

        return TrackingContext(strategy)



    def test_same_person_keeps_id(self):

        context = self.create_context()

        frame1 = [
            make_detection([100, 120, 160, 240])
        ]

        frame2 = [
            make_detection([104, 122, 164, 242])
        ]

        results1 = context.update(frame1)
        results2 = context.update(frame2)

        self.assertEqual(len(results1), 1)
        self.assertEqual(len(results2), 1)

        self.assertEqual(
            results1[0]["track_id"],
            results2[0]["track_id"]
        )



    def test_different_person_gets_new_id(self):

        context = self.create_context()

        frame1 = [
            make_detection([100, 120, 160, 240])
        ]

        frame2 = [
            make_detection([400, 300, 450, 400])
        ]

        results1 = context.update(frame1)
        results2 = context.update(frame2)

        self.assertEqual(len(results1), 1)
        self.assertEqual(len(results2), 1)

        self.assertNotEqual(
            results1[0]["track_id"],
            results2[0]["track_id"]
        )



    def test_strategy_returns_track_id(self):

        strategy = create_strategy(
            "iou",
            IMAGE_SHAPE
        )

        detections = [
            make_detection([50, 60, 110, 190])
        ]

        results = strategy.update(detections)

        self.assertEqual(len(results), 1)

        self.assertIn(
            "track_id",
            results[0]
        )



    def test_smoothing_decorator(self):

        strategy = create_strategy(
            "iou",
            IMAGE_SHAPE
        )

        strategy = SmoothingDecorator(
            strategy,
            alpha=0.5
        )

        context = TrackingContext(strategy)

        frame1 = [
            make_detection([100, 120, 160, 240])
        ]

        frame2 = [
            make_detection([104, 122, 164, 242])
        ]

        results1 = context.update(frame1)
        results2 = context.update(frame2)

        self.assertEqual(
            results1[0]["track_id"],
            results2[0]["track_id"]
        )

        smoothed_box = results2[0]["bbox_xyxy"]

        expected_box = [
            102.0,
            121.0,
            162.0,
            241.0
        ]

        for actual, expected in zip(
            smoothed_box,
            expected_box
        ):
            self.assertAlmostEqual(
                actual,
                expected
            )



    def test_class_voting_decorator(self):

        strategy = create_strategy(
            "iou",
            IMAGE_SHAPE
        )

        strategy = ClassVotingDecorator(
            strategy
        )

        context = TrackingContext(strategy)

        frame1 = [
            make_detection(
                [100, 120, 160, 240],
                cls="person"
            )
        ]

        frame2 = [
            make_detection(
                [102, 121, 162, 241],
                cls="person"
            )
        ]

        frame3 = [
            make_detection(
                [104, 122, 164, 242],
                cls="car"
            )
        ]

        results1 = context.update(frame1)
        results2 = context.update(frame2)
        results3 = context.update(frame3)

        self.assertEqual(
            results1[0]["track_id"],
            results2[0]["track_id"]
        )

        self.assertEqual(
            results2[0]["track_id"],
            results3[0]["track_id"]
        )


        self.assertEqual(
            results3[0]["cls"],
            "person"
        )



    def test_border_decorator(self):

        strategy = create_strategy(
            "iou",
            IMAGE_SHAPE
        )

        strategy = BorderDecorator(
            strategy,
            IMAGE_SHAPE
        )

        context = TrackingContext(strategy)

        detections = [
            make_detection([-10, -20, 60, 100])
        ]

        results = context.update(detections)

        self.assertEqual(len(results), 1)

        x1, y1, x2, y2 = (
            results[0]["bbox_xyxy"]
        )

        self.assertGreaterEqual(x1, 0)
        self.assertGreaterEqual(y1, 0)

        self.assertLessEqual(
            x2,
            IMAGE_SHAPE[1]
        )

        self.assertLessEqual(
            y2,
            IMAGE_SHAPE[0]
        )


    def test_multiple_decorators(self):

        strategy = create_strategy(
            "iou",
            IMAGE_SHAPE
        )

        strategy = ClassVotingDecorator(strategy)

        strategy = SmoothingDecorator(
            strategy,
            alpha=0.5
        )

        strategy = BorderDecorator(
            strategy,
            IMAGE_SHAPE
        )

        context = TrackingContext(strategy)

        frame1 = [
            make_detection([100, 120, 160, 240])
        ]

        frame2 = [
            make_detection([104, 122, 164, 242])
        ]

        results1 = context.update(frame1)
        results2 = context.update(frame2)

        self.assertEqual(len(results1), 1)
        self.assertEqual(len(results2), 1)

        self.assertEqual(
            results1[0]["track_id"],
            results2[0]["track_id"]
        )

        self.assertIn(
            "bbox_xyxy",
            results2[0]
        )

        self.assertIn(
            "cls",
            results2[0]
        )



    def test_observer_notification(self):

        class RecordingObserver:

            def __init__(self):
                self.events = []

            def update(self, event):
                self.events.append(event)

        context = self.create_context()

        observer = RecordingObserver()

        context.subscribe(observer)

        detections = [
            make_detection([100, 120, 160, 240])
        ]

        results = context.update(
            detections,
            frame_data={
                "frame_idx": 0,
                "detections": detections
            }
        )

        self.assertEqual(
            len(observer.events),
            1
        )

        event = observer.events[0]

        self.assertEqual(
            event.frame_idx,
            0
        )

        self.assertEqual(
            event.detections[0]["track_id"],
            results[0]["track_id"]
        )


        context.unsubscribe(observer)

        context.update(
            detections,
            frame_data={
                "frame_idx": 1,
                "detections": detections
            }
        )


        self.assertEqual(
            len(observer.events),
            1
        )


if __name__ == "__main__":
    unittest.main()
