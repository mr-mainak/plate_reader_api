from contextlib import asynccontextmanager

import httpx
import uvicorn
from fastapi import FastAPI
from app.api.routes import router
from app.config import settings
from app.logging_config import configure_logging

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Reuse one async HTTP client across requests instead of creating a
    # new TCP connection/client for every OCR inference.
    timeout = httpx.Timeout(settings.vllm_timeout)
    async with httpx.AsyncClient(timeout=timeout) as client:
        app.state.http_client = client
        yield


app = FastAPI(
    title="Plate Reader API",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(router)

if __name__ == "__main__":

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        reload=False,
    )
