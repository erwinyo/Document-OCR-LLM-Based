# Built-in package
import os
from dataclasses import dataclass, field
import time

# Third party package

# Local package
from base.config import logger
from utils.azure_tools import (
    azure_document_intelligence_client,
    extract_angle_from_azure_result,
    extract_paragraphs_with_horizontal_selection,
    extract_words_with_horizontal_selection_v2,
)
from .helper import compress_image



@dataclass(frozen=False, kw_only=False, match_args=False, slots=False)
class AzureOCR:
    config: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        pass

    def preprocess(self, data):
        return data

    def postprocess(self, data):
        return data

    def process(self, image, raw_result: bool = False):
        image = compress_image(image, max_size=2 * 1024 * 1024)

        dip = azure_document_intelligence_client(file_path_or_numpy=image)
        words_dip = dip.pages[0]
        paragraphs_dip = dip.paragraphs

        ocr_angle = extract_angle_from_azure_result(result_of_one_page=words_dip)
        # result, length = extract_paragraphs_with_horizontal_selection(
        #     paragraphs_of_one_page=paragraphs_dip, tolerance=5
        # )
        result, length = extract_words_with_horizontal_selection_v2(dip, tolerance=5)

        if raw_result:
            return {
                "angle": ocr_angle,
                "paragraphs": result,
                "length": length,
            }

        result = self.postprocess(result)
        return {
            "angle": ocr_angle,
            "paragraphs": result,
            "length": length,
        }
