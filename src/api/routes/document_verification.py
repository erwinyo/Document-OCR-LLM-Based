# Built-in imports
import os
import json
import uuid

# Third party imports
import cv2
import numpy as np
from fastapi import APIRouter, Depends, Request, HTTPException, File, UploadFile
from fastapi.responses import Response, JSONResponse, FileResponse, StreamingResponse

# Local imports
from base.config import logger, document_verification_vision_llm_user_config
from app.document_verification_vision_llm import DocumentVerification
from .helper import convert_ifd_rational
from utils.calculation import generate_identities


document_verification = DocumentVerification(
    config=document_verification_vision_llm_user_config
)

router = APIRouter(prefix="/document-verification", tags=["document-verification"])


@router.post("/verify", tags=["document-verification"])
async def verify(document_type: str, file: UploadFile = File(...)):
    try:
        # 1. Inspect the filename to determine file type
        _, file_extension = os.path.splitext(file.filename.lower())
        image_info = None

        # 2. Read the file bytes
        file_bytes = file.file.read()

        # 3. Branch based on extension
        if file_extension in {".jpg", ".jpeg", ".png"}:
            np_arr = np.frombuffer(file_bytes, np.uint8)
            open_cv_image = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        else:
            return JSONResponse({"error": "Unsupported file type."}, status_code=400)

        # 4. Process the image
        logger.info("Process the image")
        result, processed_image = document_verification.process(
            image=open_cv_image,
            document_type=document_type,
            id=generate_identities(),
            image_info=image_info,
        )
        if processed_image is None:
            processed_image = open_cv_image

        processed_image = cv2.cvtColor(processed_image, cv2.COLOR_BGR2RGB)

        # 5. Serialize the result
        result = json.dumps(result, default=convert_ifd_rational)
        result = json.loads(result)

        # 6. Return the result
        return JSONResponse(result)

    except Exception as e:
        logger.error(f"Error in verify_document_upload: {e}", exc_info=True)
        return JSONResponse(
            {"error": "An error occurred during verification."}, status_code=500
        )
