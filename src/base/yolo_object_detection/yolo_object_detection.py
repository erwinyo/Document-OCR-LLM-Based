# Built-in package
import os
from dataclasses import dataclass, field

# Third party package
import torch
import supervision as sv
from ultralytics import YOLO
from dotenv import load_dotenv

# Local package
from base.config import (
    logger,
    yolo_detection_ktp_model_config,
    yolo_detection_ktp_predict_config,
)

load_dotenv()


@dataclass(frozen=False, kw_only=False, match_args=False, slots=False)
class YOLOObjectDetection:
    config: dict = field(default_factory=dict)

    _model: YOLO = field(init=False, repr=False)

    def __post_init__(self) -> None:
        logger.info("Initializing YOLOObjectDetection class.")
        self._model = YOLO(**yolo_detection_ktp_model_config)

    def preprocess(self, data):
        logger.info("Preprocessing data for YOLOObjectDetection class.")
        return data

    def postprocess(self, data):
        logger.info("Preprocessing data for YOLOObjectDetection class.")
        return data

    def process(self, image, raw_result: bool = False):
        logger.info("Processing data YOLOObjectDetection class.")

        with torch.no_grad():
            results = self._model.predict(image, **yolo_detection_ktp_predict_config)[0]

        # Compile result to supervision
        detections = sv.Detections.from_ultralytics(results)

        if raw_result:
            return detections

        detections = self.postprocess(detections)
        return detections
