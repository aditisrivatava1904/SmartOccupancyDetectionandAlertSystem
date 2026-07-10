"""
detection.py
------------
Wraps a YOLO object-detection model and exposes a simple API for
detecting and counting people in a single video frame.

This mirrors the detection component used in the earlier PPE Safety
Compliance project, but filters for the "person" class only.
"""

import cv2
from ultralytics import YOLO

import config


class PersonDetector:
    def __init__(
        self,
        weights: str = config.MODEL_WEIGHTS,
        conf_threshold: float = config.CONFIDENCE_THRESHOLD,
        person_class_id: int = config.PERSON_CLASS_ID,
    ):
        self.model = YOLO(weights)
        self.conf_threshold = conf_threshold
        self.person_class_id = person_class_id

    def detect(self, frame):
        """
        Run detection on a single BGR frame (as returned by cv2.VideoCapture).

        Returns:
            annotated_frame: frame with bounding boxes drawn on detected people
            person_count: int, number of people detected above the
                           confidence threshold
        """
        results = self.model(
            frame,
            classes=[self.person_class_id],  # only look for "person"
            conf=self.conf_threshold,
            verbose=False,
        )[0]

        person_count = 0
        annotated_frame = frame.copy()

        for box in results.boxes:
            confidence = float(box.conf[0])
            if confidence < self.conf_threshold:
                continue  # extra safety net on top of the model-level filter

            person_count += 1

            x1, y1, x2, y2 = map(int, box.xyxy[0])
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 200, 0), 2)
            label = f"person {confidence:.2f}"
            cv2.putText(
                annotated_frame,
                label,
                (x1, max(y1 - 8, 0)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 200, 0),
                2,
            )

        # Overlay the running count on the frame itself
        cv2.putText(
            annotated_frame,
            f"People Count: {person_count}",
            (15, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.0,
            (0, 0, 255) if person_count > config.OCCUPANCY_THRESHOLD else (0, 200, 0),
            2,
        )

        return annotated_frame, person_count
