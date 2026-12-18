import json
import sys
from dataclasses import dataclass
from pathlib import Path


def get_config_path() -> Path:
    """Locate config.json next to the executable or project root."""

    if getattr(sys, "frozen", False):
        base_dir = Path(sys.executable).resolve().parent
    else:
        base_dir = Path(__file__).resolve().parent.parent

    return base_dir / "app/config.json"


@dataclass(frozen=True)
class Settings:
    vllm_url: str
    vllm_model: str
    vllm_timeout: float
    health_timeout: float
    max_upload_mb: float
    preprocess_threshold: int
    plate_prompt: str


def load_settings() -> Settings:

    config_path = get_config_path()

    if not config_path.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {config_path}"
        )

    with open(config_path, "r", encoding="utf-8") as file:
        config = json.load(file)

    return Settings(
        vllm_url=config["vllm"]["url"].rstrip("/"),
        vllm_model=config["vllm"]["model"],
        vllm_timeout=float(config["vllm"]["timeout"]),
        health_timeout=float(config["vllm"]["health_timeout"]),
        max_upload_mb=float(config["ocr"]["max_upload_mb"]),
        preprocess_threshold=int(config["ocr"]["preprocess_threshold"]),
        plate_prompt=config["ocr"]["prompt"],
    )


settings = load_settings()
