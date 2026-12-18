import logging
import time

import httpx

from app.config import Settings
from app.core.inference import OCRBackendError, infer_image
from app.core.plate_cleaner import evaluate_ocr_output
from app.core.preprocessing import create_black_only_image

logger = logging.getLogger("plate-reader")


async def read_plate(
    image_bytes: bytes,
    filename: str,
    client: httpx.AsyncClient,
    config: Settings,
) -> dict:
    """
    Run original-image OCR, then retry with a black-only image if the
    first result fails state-code validation.
    """
    started_at = time.perf_counter()

    raw = await infer_image(image_bytes, "image/jpeg", client, config)
    result = evaluate_ocr_output(raw)
    retry_used = False

    if not result["state_code_valid"]:
        processed_image = create_black_only_image(
            image_bytes,
            config.preprocess_threshold,
        )
        retry_raw = await infer_image(
            processed_image,
            "image/png",
            client,
            config,
        )
        result = evaluate_ocr_output(retry_raw)
        retry_used = True

        logger.info(
            "Retry file=%s plate=%r raw=%r",
            filename,
            result["plate_number"],
            result["raw"][:120],
        )

    elapsed_ms = round((time.perf_counter() - started_at) * 1000)

    logger.info(
        "file=%s plate=%r state=%s valid=%s retry=%s raw=%r elapsed_ms=%d",
        filename,
        result["plate_number"],
        result["state_code"],
        result["state_code_valid"],
        retry_used,
        result["raw"],
        elapsed_ms,
    )

    return {
        **result,
        "preprocessed_retry": retry_used,
        "elapsed_ms": elapsed_ms,
    }


def validate_jpeg_upload(
    filename: str | None,
    data: bytes,
    config: Settings,
) -> None:
    """Validate uploaded filename, size and JPEG signature."""
    normalized_filename = (filename or "").lower()

    if not normalized_filename.endswith((".jpg", ".jpeg")):
        raise ValueError("Only .jpg / .jpeg uploads are supported")

    if not data:
        raise ValueError("Uploaded file is empty")

    if len(data) > config.max_upload_mb * 1024 * 1024:
        raise OverflowError(
            f"File exceeds {config.max_upload_mb:.0f} MB limit"
        )

    if not data.startswith(b"\xff\xd8\xff"):
        raise ValueError("Content is not a valid JPEG image")
