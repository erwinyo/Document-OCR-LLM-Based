# Built-in package
import time
import base64
from dataclasses import dataclass, field

# Third party package
import cv2
import supervision as sv
from dotenv import load_dotenv

# Local package
from app.utils.document_vision_llm import (
    convert_alphabet_to_numeric,
    validate_numeric_id,
    convert_empty_string_to_none,
    general_document_validation,
    general_document_validation_reason_message,
)

from base.config import (
    logger,
    yolo_detection_ktp_user_config,
    paddleocr_user_config,
    openai_ocr_user_config,
    LIST_OF_DOCUMENT_TYPES,
    AZURE_CLEAR_THRESHOLD,
)
from base.yolo_object_detection import YOLOObjectDetection
from base.paddleocr_ocr import PaddleOCROCR
from base.azure_ocr import AzureOCR
from base.openai_ocr import OpenAIOCR
from .helper import (
    document_title_validation,
    document_title_validation_reason_message,
    convert_snake_case_to_camel_case_with_space,
)

load_dotenv()


@dataclass(frozen=False, kw_only=False, match_args=False, slots=False)
class DocumentVerification:
    config: dict = field(default_factory=dict)

    _detection_model: YOLOObjectDetection = field(init=False, repr=False)
    _orientation_model: PaddleOCROCR = field(init=False, repr=False)
    _ocr_model_2: AzureOCR = field(init=False, repr=False)
    _ocr_model: OpenAIOCR = field(init=False, repr=False)
    _box_annotator: sv.BoxAnnotator = field(init=False, repr=False)
    _label_annotator: sv.LabelAnnotator = field(init=False, repr=False)

    def __post_init__(self) -> None:
        logger.info("Initializing DocumentVerification class.")

        # Boot up all the model
        logger.info("Booting up all the model.")
        self._detection_model = YOLOObjectDetection(
            config=yolo_detection_ktp_user_config
        )
        # self._orientation_model = TesseractOCR(config=tesseract_ocr_user_config)
        self._orientation_model = PaddleOCROCR(config=paddleocr_user_config)
        self._azure_model_idp = AzureOCR(config={})
        self._ocr_model = OpenAIOCR(config=openai_ocr_user_config)

        # Annotator
        logger.info("Booting up all the annotator.")
        self._box_annotator = sv.BoxAnnotator()
        self._label_annotator = sv.LabelAnnotator()

    def preprocess(self, data):
        logger.info("Preprocessing data for DocumentVerification class.")
        return data

    def postprocess(self, data):
        logger.info("Postprocessing data for DocumentVerification class.")
        return data

    def process(
        self,
        image,
        document_type,
        id,
        image_info: dict = None,
        raw_result: bool = False,
    ):
        logger.info("Processing data DocumentVerification class.")

        start_time = time.time()

        return_value = {
            "ocr_id": id,
            "metadata": {"rotation": image_info},
        }

        if document_type == "ktp":
            logger.info("Getting detections.")
            detections = self._detection_model.process(image)
            if detections.xyxy.size == 0:
                logger.warning("KTP is not detected.")
                return {
                    "ocr_id": id,
                    "message": {
                        "status": "invalid document",
                        "errors": ["INVALID: KTP is not detected."],
                        "reason_message": ["Invalid: KTP is not detected."],
                        "reason_message_short": "KTP is not detected.",
                    },
                    "validation": {},
                    "ocr_result": {},
                }, None
            logger.trace(f"Detections: {detections.xyxy}")

            # Crop the image and add white pixels margin
            logger.info("Cropping the image and adding white pixels margin.")
            cropped_image = image[
                int(detections.xyxy[0][1]) : int(detections.xyxy[0][3]),
                int(detections.xyxy[0][0]) : int(detections.xyxy[0][2]),
            ]
            logger.debug(f"Cropped image shape: {cropped_image.shape}")
            h, w = cropped_image.shape[:2]
            top_bottom_border = int(h * 0.15)
            logger.debug(f"Top bottom border: {top_bottom_border}")
            left_right_border = int(w * 0.15)
            logger.debug(f"Left right border: {left_right_border}")
            border_width = min(top_bottom_border, left_right_border)
            logger.debug(f"Border width: {border_width}")

            cropped_image = cv2.copyMakeBorder(
                cropped_image,
                border_width,
                border_width,
                border_width,
                border_width,
                cv2.BORDER_CONSTANT,
                value=[255, 255, 255],
            )
            logger.debug(
                f"Cropped image shape after adding border: {cropped_image.shape}"
            )

            original_image = image
            processed_image = cropped_image
        else:
            processed_image = image

        success_message = {"status": "", "errors": [], "reason_message": []}
        validation = {}
        reading = {}

        # OCR
        if document_type == "ktp":
            logger.info("Processing KTP image with OCR.")

            try:
                orientation_results = self._orientation_model.orientation_detection(
                    processed_image
                )
            except Exception as e:
                raise RuntimeError(f"Orientation detection failed: {e}")

            raw_rotation = orientation_results["final_orientation"]
            return_value["metadata"]["rotation"] = raw_rotation

            rotated_image = processed_image
            rotated_original_image = original_image
            rotation = -1
            if raw_rotation == 90:
                rotation = cv2.ROTATE_90_COUNTERCLOCKWISE
            elif raw_rotation == 180:
                rotation = cv2.ROTATE_180
            elif raw_rotation == 270:
                rotation = cv2.ROTATE_90_CLOCKWISE

            if rotation != -1:
                rotated_image = cv2.rotate(rotated_image, rotation)
                rotated_original_image = cv2.rotate(original_image, rotation)

            processed_image = rotated_image
            processed_original_image = rotated_original_image
            pre_results = self._azure_model_idp.process(processed_image)
            if pre_results["length"] >= AZURE_CLEAR_THRESHOLD[document_type]:
                clear_flag = True
            else:
                clear_flag = False

            # Encode the rotated image to bytes
            is_success, buffer = cv2.imencode(".jpg", rotated_original_image)
            image_bytes = buffer.tobytes()
            # Encode the rotated image to base64
            base64_image = base64.b64encode(image_bytes).decode("utf-8")

            # OCR
            prompt = "Below is a paragraph extracted via OCR. Treat this text as ground‑truth and rely on it exclusively to maximize accuracy.\n"
            prompt += pre_results["paragraphs"]
            prompt += "\n"
            prompt += "=" * 40 + "\n"
            prompt += "\n"
            prompt += self.config["ocr_prompts"][document_type]
            reading = self._ocr_model.process(
                image_input=base64_image,
                action="ocr",
                base64_input=True,
                prompt=prompt,
                schema=self.config["schemas"][document_type],
            )
            document_context = reading.get("document_context")

            # Encode the rotated image to bytes
            is_success, buffer = cv2.imencode(".jpg", rotated_image)
            image_bytes = buffer.tobytes()
            # Encode the rotated image to base64
            base64_image = base64.b64encode(image_bytes).decode("utf-8")

            # OCR
            prompt = "Below is a paragraph extracted via OCR. Treat this text as ground‑truth and rely on it exclusively to maximize accuracy.\n"
            prompt += pre_results["paragraphs"]
            prompt += "\n"
            prompt += "=" * 40 + "\n"
            prompt += "\n"
            prompt += self.config["ocr_prompts"][document_type]
            reading = self._ocr_model.process(
                image_input=base64_image,
                action="ocr",
                base64_input=True,
                prompt=prompt,
                schema=self.config["schemas"][document_type],
            )
            reading["document_context"] = document_context

            # Verification
            logger.info("Processing KTP image - Change numeric.")
            numeric_ids = ["nik"]
            for key in numeric_ids:
                reading[key] = convert_alphabet_to_numeric(reading[key])
            reading = convert_empty_string_to_none(reading)

            # Add validation keys from the reading
            logger.info("Processing KTP image - add validation keys for reading.")
            validation = {
                "title": "KARTU TANDA PENDUDUK",
                "color": reading.get("color"),
                "signature": reading.get("signature"),
                "document_context": reading.get("document_context"),
                # "document_scanned": reading.get("document_scanned")
            }
            # Remove the validation keys from the reading
            reading.pop("color", None)
            reading.pop("signature", None)
            reading.pop("document_context", None)
            # reading.pop("document_scanned", None)

            reading["file_clear"] = clear_flag

            # Validation
            logger.info("Processing KTP image - general document validation.")
            success_message = {"status": "", "errors": [], "reason_message": []}
            success_message["errors"] = general_document_validation(
                validation
            ) + document_title_validation(validation, document_type)
            success_message["reason_message"] = (
                general_document_validation_reason_message(validation)
                + document_title_validation_reason_message(validation, document_type)
            )

            for key in numeric_ids:
                flag, msg = validate_numeric_id(reading[key], key)
                if not flag:
                    success_message["errors"].append(f"WARNING: {key} {msg}.")
                    success_message["reason_message"].append(
                        f"Warning: {convert_snake_case_to_camel_case_with_space(key)} {msg}."
                    )

            if validation["color"] != "colored":
                success_message["errors"].append(
                    f'INVALID: color {validation["color"]} is invalid.'
                )
                success_message["reason_message"].append(f"Invalid: Document color.")

            if raw_rotation != 0:
                success_message["errors"].append(
                    f"WARNING: Document detected is rotated {raw_rotation} degrees."
                )
                success_message["reason_message"].append(
                    f"Warning: The document is rotated {raw_rotation} degrees."
                )

        elif document_type == "kk":
            logger.info("Processing KK image with OCR.")
            try:
                orientation_results = self._azure_model_idp.process(processed_image)
            except Exception as e:
                raise RuntimeError(f"Orientation detection failed: {e}")

            raw_rotation = orientation_results["angle"]
            angle_classes = [0, 90, 180, 270]
            minimum = 1000
            for angle_class in angle_classes:
                diff = abs(raw_rotation - angle_class)
                if diff < minimum:
                    minimum = diff
                    raw_rotation = angle_class
            return_value["metadata"]["rotation"] = raw_rotation

            rotated_image = processed_image
            rotation = -1
            if raw_rotation == 90:
                rotation = cv2.ROTATE_90_COUNTERCLOCKWISE
            elif raw_rotation == 180:
                rotation = cv2.ROTATE_180
            elif raw_rotation == 270:
                rotation = cv2.ROTATE_90_CLOCKWISE

            if rotation != -1:
                rotated_image = cv2.rotate(rotated_image, rotation)

            processed_image = rotated_image
            pre_results = self._azure_model_idp.process(processed_image)
            if pre_results["length"] >= AZURE_CLEAR_THRESHOLD[document_type]:
                clear_flag = True
            else:
                clear_flag = False

            # Encode the rotated image to bytes
            is_success, buffer = cv2.imencode(".jpg", rotated_image)
            image_bytes = buffer.tobytes()
            # Encode the rotated image to base64
            base64_image = base64.b64encode(image_bytes).decode("utf-8")

            # OCR
            prompt = "Below is a paragraph extracted via OCR. Treat this text as ground‑truth and rely on it exclusively to maximize accuracy.\n"
            prompt += pre_results["paragraphs"]
            prompt += "\n"
            prompt += "=" * 40 + "\n"
            prompt += "\n"
            prompt += self.config["ocr_prompts"][document_type]
            reading = self._ocr_model.process(
                image_input=base64_image,
                action="ocr",
                base64_input=True,
                prompt=prompt,
                schema=self.config["schemas"][document_type],
            )

            # Verification
            logger.info("Processing KK image - Change numeric.")
            numeric_ids = ["family_card_number"]
            for key in numeric_ids:
                reading[key] = convert_alphabet_to_numeric(reading[key])
            reading = convert_empty_string_to_none(reading)

            logger.info("Processing KK image - add validation keys for reading.")
            validation = {
                "title": reading.get("title"),
                "document_context": reading.get("document_context"),
            }
            # Remove the validation keys from the reading
            reading["family_card_header"]["garuda_bird_logo"] = reading.get(
                "garuda_bird_logo"
            )
            reading["family_card_header"]["signature"] = reading.get("signature")
            reading.pop("garuda_bird_logo", None)
            reading.pop("signature", None)
            reading.pop("document_context", None)

            reading["file_clear"] = clear_flag

            # Validation
            logger.info("Processing KK image - general document validation.")
            success_message = {"status": "", "errors": [], "reason_message": []}
            success_message["errors"] = general_document_validation(
                validation
            ) + document_title_validation(validation, document_type)
            success_message["reason_message"] = (
                general_document_validation_reason_message(validation)
                + document_title_validation_reason_message(validation, document_type)
            )

            for key in numeric_ids:
                flag, msg = validate_numeric_id(reading[key], key)
                if not flag:
                    success_message["errors"].append(f"WARNING: {key} {msg}.")
                    success_message["reason_message"].append(
                        f"Warning: {convert_snake_case_to_camel_case_with_space(key)} {msg}."
                    )

            if raw_rotation != 0:
                success_message["errors"].append(
                    f"WARNING: Document detected is rotated {raw_rotation} degrees."
                )
                success_message["reason_message"].append(
                    f"Warning: The document is rotated {raw_rotation} degrees."
                )

        elif document_type == "birth_certificate":
            logger.info("Processing Birth Certificate image with OCR.")
            try:
                orientation_results = self._orientation_model.orientation_detection(
                    processed_image
                )
            except Exception as e:
                raise RuntimeError(f"Orientation detection failed: {e}")

            raw_rotation = orientation_results["final_orientation"]
            return_value["metadata"]["rotation"] = raw_rotation

            rotated_image = processed_image
            rotation = -1
            if raw_rotation == 90:
                rotation = cv2.ROTATE_90_COUNTERCLOCKWISE
            elif raw_rotation == 180:
                rotation = cv2.ROTATE_180
            elif raw_rotation == 270:
                rotation = cv2.ROTATE_90_CLOCKWISE

            if rotation != -1:
                rotated_image = cv2.rotate(rotated_image, rotation)

            processed_image = rotated_image
            pre_results = self._azure_model_idp.process(processed_image)
            if pre_results["length"] >= AZURE_CLEAR_THRESHOLD[document_type]:
                clear_flag = True
            else:
                clear_flag = False

            # Encode the rotated image to bytes
            is_success, buffer = cv2.imencode(".jpg", rotated_image)
            image_bytes = buffer.tobytes()
            # Encode the rotated image to base64
            base64_image = base64.b64encode(image_bytes).decode("utf-8")

            # OCR
            prompt = "Below is a paragraph extracted via OCR. Treat this text as ground‑truth and rely on it exclusively to maximize accuracy. The ground truth is made using a traditional OCR model, so the value reorganized probably not match the original layout perfectly. You are encouraged to fully use the value and assign it to the correct columns or attributes.\n"
            prompt += pre_results["paragraphs"]
            prompt += "\n"
            prompt += "=" * 40 + "\n"
            prompt += "\n"
            prompt += self.config["ocr_prompts"][document_type]
            reading = self._ocr_model.process(
                image_input=base64_image,
                action="ocr",
                base64_input=True,
                prompt=prompt,
                schema=self.config["schemas"][document_type],
            )
            reading = convert_empty_string_to_none(reading)

            # Verification
            # Add validation keys from the reading
            logger.info(
                "Processing Birth Certificate image - add validation keys for reading."
            )
            validation = {
                "title": reading.get("title"),
                # "garuda_bird_logo": reading.get("garuda_bird_logo"),
                "document_context": reading.get("document_context"),
                "signature": reading.get("signature"),
                # "document_scanned": reading.get("document_scanned")
            }
            # Remove the validation keys from the reading
            reading["content"]["garuda_bird_logo"] = reading.get("garuda_bird_logo")
            reading.pop("garuda_bird_logo", None)
            reading.pop("document_context", None)
            reading.pop("signature", None)
            # reading.pop("document_scanned", None)

            reading["file_clear"] = clear_flag

            # Validation
            logger.info(
                "Processing Birth Certificate image - general document validation."
            )
            success_message = {"status": "", "errors": [], "reason_message": []}
            success_message["errors"] = general_document_validation(
                validation
            ) + document_title_validation(validation, document_type)
            success_message["reason_message"] = (
                general_document_validation_reason_message(validation)
                + document_title_validation_reason_message(validation, document_type)
            )

            if raw_rotation != 0:
                success_message["errors"].append(
                    f"WARNING: Document detected is rotated {raw_rotation} degrees."
                )
                success_message["reason_message"].append(
                    f"Warning: The document is rotated {raw_rotation} degrees."
                )

        # Check if there is invalid message
        flag = True
        for error in success_message["errors"]:
            if error.startswith("INVALID:"):
                flag = False
                break
        if flag:
            success_message["status"] = "valid"
        else:
            success_message["status"] = "invalid document"

        if success_message["status"] == "valid":
            success_message["reason_message_short"] = "Document detected is valid."
        else:
            success_message["reason_message_short"] = (
                f"Please reupload document. Document detected is not {convert_snake_case_to_camel_case_with_space(document_type)}."
            )

        logger.debug(f"success_message: {success_message}")
        logger.debug(f"validation: {validation}")
        logger.debug(f"ocr_result: {reading}")

        return_value["message"] = success_message
        return_value["validation"] = validation
        return_value["ocr_result"] = reading

        finish_time = time.time()
        logger.info(f"Processing time: {finish_time - start_time} seconds")

        if raw_result:
            return return_value, processed_image

        return_value = self.postprocess(return_value)
        return return_value, processed_image
