
from tracking_strategies import create_strategy
from tracking_context import TrackingContext
from decorators.smoothing_decorator import SmoothingDecorator


def main():



    image_shape = (480, 640)


    # Creiamo la strategia IoU tramite
    # l'interfaccia comune della libreria.
    strategy = create_strategy(
        "iou",
        image_shape
    )



    # Aggiungiamo Smoothing per ridurre
    # le oscillazioni delle bounding box.
    strategy = SmoothingDecorator(
        strategy,
        alpha=0.5
    )



    context = TrackingContext(strategy)



    # Simuliamo tre frame consecutivi,
    # contenenti la stessa persona.
    frames = [
        [
            {
                "bbox_xyxy": [100, 120, 160, 240],
                "cls": "person",
                "score": 0.95
            }
        ],
        [
            {
                "bbox_xyxy": [104, 122, 164, 242],
                "cls": "person",
                "score": 0.92
            }
        ],
        [
            {
                "bbox_xyxy": [107, 124, 167, 244],
                "cls": "person",
                "score": 0.93
            }
        ]
    ]



    for frame_idx, detections in enumerate(
        frames,
        start=1
    ):

        # Il Context esegue il tracking
        # attraverso la Strategy selezionata.
        results = context.update(
            detections
        )

        print(f"\nFRAME {frame_idx}")

        for detection in results:

            track_id = detection["track_id"]
            bbox = detection["bbox_xyxy"]
            cls = detection["cls"]
            score = detection["score"]

            print(f"Track ID: {track_id}")
            print(f"Classe: {cls}")
            print(f"Bounding box: {bbox}")
            print(f"Confidence: {score}")

    print("\nEsempio completato.")


if __name__ == "__main__":
    main()
