# Built-in package
import os
from typing import Tuple
from io import BytesIO
from dataclasses import dataclass, field
import base64
from enum import IntEnum

# Third party package
import cv2
import requests
import numpy as np
from paddleocr import DocImgOrientationClassification

# Local package
from base.config import (
    paddleocr_user_config,
    paddleocr_ocr_model_config,
    paddleocr_orientation_model_config,
)


class Angle(IntEnum):
    DEG_0 = 0
    DEG_90 = 90
    DEG_180 = 180
    DEG_270 = 270


@dataclass(frozen=False, kw_only=False, match_args=False, slots=False)
class PaddleOCROCR:
    config: dict = field(default_factory=dict)

    _model: DocImgOrientationClassification = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._model = DocImgOrientationClassification(
            model_name="PP-LCNet_x1_0_doc_ori",
            device="gpu:0",
        )

    def preprocess(self, data):
        return data

    def postprocess(self, data):
        return data

    def _detect_angle(
        self, img: np.ndarray, conf_threshold: float = 0.80
    ) -> Tuple[int, int]:
        result = self._model.predict(img)[0]
        angle = int(result["label_names"][0])
        score = float(result["scores"][0])
        if score < conf_threshold:
            print(f"[warn] low confidence: {score:.2f}")
        return angle, score

    def orientation_detection(self, img):
        success, buffer = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
        if not success:
            raise RuntimeError("cv2.imencode failed")

        angle, score = self._detect_angle(img=buffer)

        return {"angle": angle, "score": score, "final_orientation": angle}
