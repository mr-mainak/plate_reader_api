import base64
import logging

import httpx

from app.config import Settings

logger = logging.getLogger(__name__)


class OCRBackendError(Exception):
    """Raised when the vLLM OCR backend cannot return a usable response."""

    def __init__(self, message: str, http_status: int = 502):
        super().__init__(message)
        self.http_status = http_status


async def infer_image(
    image_bytes: bytes,
    mime_type: str,
    client: httpx.AsyncClient,
    config: Settings,
) -> str:
    """Send an image to the vLLM OpenAI-compatible chat-completions endpoint."""
    encoded_image = base64.b64encode(image_bytes).decode("ascii")

    payload = {
        "model": config.vllm_model,
        "messages": [{
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{mime_type};base64,{encoded_image}"
                    },
                },
                {"type": "text", "text": config.plate_prompt},
            ],
        }],
        "temperature": 0.0,
        "max_tokens": 256,
    }

    try:
        response = await client.post(
            f"{config.vllm_url}/v1/chat/completions",
            json=payload,
        )
    except httpx.TimeoutException as exc:
        raise OCRBackendError(
            f"OCR backend did not respond within {config.vllm_timeout:.0f}s",
            http_status=504,
        ) from exc
    except httpx.HTTPError as exc:
        raise OCRBackendError(
            f"Cannot reach OCR backend at {config.vllm_url}: {exc}",
            http_status=502,
        ) from exc

    if response.status_code != 200:
        raise OCRBackendError(
            f"OCR backend returned {response.status_code}: {response.text[:300]}",
            http_status=502,
        )

    try:
        content = response.json()["choices"][0]["message"]["content"]
        if not isinstance(content, str):
            raise TypeError("message.content is not a string")
        return content.strip()
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise OCRBackendError(
            f"Unexpected backend response shape: {exc}",
            http_status=502,
        ) from exc


async def check_backend(client: httpx.AsyncClient, config: Settings) -> bool:
    """Return whether the configured vLLM endpoint is reachable."""
    try:
        response = await client.get(
            f"{config.vllm_url}/v1/models",
            timeout=config.health_timeout,
        )
        return response.status_code == 200
    except httpx.HTTPError:
        logger.exception("Could not reach vLLM health endpoint")
        return False
