# Built-in package
import os
import io
import json
import math
import base64
import time
from dataclasses import dataclass, field

# Third party package
import cv2
import numpy as np
from PIL import Image
from openai import OpenAI
from pathlib import Path
from dotenv import load_dotenv

# Local package
from base.config import (
    logger,
)
from .helper import (
    do_orientation_correction,
    do_categorize_diploma_certificate,
    do_ocr,
)


@dataclass(frozen=False, kw_only=False, match_args=False, slots=False)
class OpenAIOCR:
    config: dict = field(default_factory=dict)

    _model: OpenAI = field(init=False, repr=False)

    def __post_init__(self) -> None:
        logger.info("Initializing OpenAIOCR class.")
        self._model = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    def preprocess(self, image_input):
        logger.info("Preprocessing data for OpenAIOCR class.")
        # Handle both file path and numpy array inputs
        if isinstance(image_input, str):
            # Validate input file
            image_file = Path(image_input)
            assert image_file.is_file(), "The provided image path does not exist."
            # Read image file
            with open(image_file, "rb") as f:
                image_bytes = f.read()
        elif "numpy" in str(type(image_input)):
            # Convert numpy array to bytes
            is_success, buffer = cv2.imencode(".jpg", image_input)
            if not is_success:
                raise ValueError("Failed to encode the numpy image")
            image_bytes = buffer.tobytes()
        else:
            raise TypeError(
                f"Unsupported input type: {type(image_input)}. Expected str path or numpy array."
            )

        # Define maximum filesize (8MB)
        MAX_FILE_SIZE = 1024 * 1024  # 8MB in bytes

        # Check if image needs resizing
        if len(image_bytes) > MAX_FILE_SIZE:
            print(
                f"Image size ({len(image_bytes)/1024/1024:.2f}MB) exceeds limit. Resizing..."
            )

            # Convert bytes to PIL Image
            img = Image.open(io.BytesIO(image_bytes))

            # Start with quality reduction
            quality = 90
            output = io.BytesIO()

            # Try reducing quality first
            img.save(output, format="JPEG", quality=quality)

            # If still too large, reduce quality further
            while output.tell() > MAX_FILE_SIZE and quality > 30:
                output = io.BytesIO()
                quality -= 10
                img.save(output, format="JPEG", quality=quality)

            # If quality reduction wasn't enough, reduce dimensions
            if output.tell() > MAX_FILE_SIZE:
                # Calculate new dimensions to maintain aspect ratio
                width, height = img.size
                ratio = min(1.0, math.sqrt(MAX_FILE_SIZE / len(image_bytes)))
                new_width = int(width * ratio)
                new_height = int(height * ratio)

                # Resize and save
                resized_img = img.resize((new_width, new_height), Image.LANCZOS)
                output = io.BytesIO()
                resized_img.save(output, format="JPEG", quality=quality)

            # Use the resized image
            output.seek(0)
            image_bytes = output.read()

        # Encode the image to base64
        np_array = np.frombuffer(image_bytes, np.uint8)
        compressed_image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)
        base64_image = base64.b64encode(image_bytes).decode("utf-8")

        return compressed_image, base64_image

    def postprocess(self, data, action=None):
        logger.info("Postprocessing data for OpenAIOCR class.")
        if action == "verification":
            pass
        elif action == "categorize_diploma_certificate":
            pass
        elif action == "lookup":
            pass
        return data

    def process(
        self,
        image_input,
        action,
        prompt,
        schema=None,
        base64_input=False,
        raw_result: bool = False,
    ):
        logger.info("Processing data OpenAIOCR class.")

        start_time = time.time()
        # Check if image_input is a base64 string
        if base64_input:
            base64_image = image_input
        else:
            compressed_image, base64_image = self.preprocess(image_input)

        if action == "ocr":
            if schema is None:
                raise ValueError("Schema must be specified for OCR.")

            # Perform OCR
            response = do_ocr(
                base64_image=base64_image,
                prompt=prompt,
                schema=schema,
                model=self._model,
                model_name=self.config["model"],
                reasoning=self.config["reasoning"],
                text=self.config["text"],
            )
            logger.debug(f"Response: {response}")

            finish_time = time.time()
            logger.info(
                f"OpenAIOCR Processing time: {finish_time - start_time:.2f} seconds"
            )

            result = json.loads(response.output_text)

            if raw_result:
                return result

            result = self.postprocess(result, action=action)
            logger.trace(f"Result: {result}")

            return result
