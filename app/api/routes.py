import logging

import httpx
from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from PIL import UnidentifiedImageError

from app.config import settings
from app.core.inference import OCRBackendError, check_backend
from app.services.ocr_service import read_plate, validate_jpeg_upload

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health")
async def health(request: Request) -> dict:
    """Application liveness and vLLM backend reachability."""
    client: httpx.AsyncClient = request.app.state.http_client
    backend_ok = await check_backend(client, settings)

    return {
        "status": "ok",
        "backend_reachable": backend_ok,
        "model": settings.vllm_model,
    }


@router.post("/ocr")
async def ocr(request: Request, file: UploadFile = File(...)) -> dict:
    """Accept a JPEG license-plate crop and return its OCR result."""
    data = await file.read()

    try:
        validate_jpeg_upload(file.filename, data, settings)
    except OverflowError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except ValueError as exc:
        status = 415 if str(exc).startswith(
            ("Only", "Content is not")
        ) else 422
        raise HTTPException(status_code=status, detail=str(exc)) from exc

    # Verify that the JPEG is decodable before sending it to the model.
    try:
        from io import BytesIO
        from PIL import Image

        with Image.open(BytesIO(data)) as image:
            image.verify()
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(
            status_code=415,
            detail="Uploaded JPEG cannot be decoded",
        ) from exc

    client: httpx.AsyncClient = request.app.state.http_client

    try:
        return await read_plate(data, file.filename or "plate.jpg", client, settings)
    except OCRBackendError as exc:
        logger.error("OCR backend error: %s", exc)
        raise HTTPException(
            status_code=exc.http_status,
            detail=str(exc),
        ) from exc
