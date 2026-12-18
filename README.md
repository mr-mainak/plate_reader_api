# Plate Reader API

Modular FastAPI service for Indian vehicle license-plate OCR.

## Architecture

```text
DeepStream C++ application
        |
        | POST multipart/form-data: file=<plate.jpg>
        v
FastAPI service :8001
        |
        +--> Validate JPEG upload
        |
        +--> OCR original image
        |
        +--> Clean OCR output and validate state code
        |
        +--> If state code invalid: create black-only image and retry
        |
        v
vLLM / PaddleOCR-VL :8000
```

The C++ application only needs to call `POST /ocr` on port 8001. It does not
need to call the vLLM endpoint directly.

## Project structure

```text
plate_reader_api/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── logging_config.py
│   ├── api/
│   │   └── routes.py
│   ├── core/
│   │   ├── state_codes.py
│   │   ├── plate_cleaner.py
│   │   ├── preprocessing.py
│   │   └── inference.py
│   └── services/
│       └── ocr_service.py
├── .env.example
└── requirements.txt
|_  main.py
```

## Setup

```bash
cd plate_reader_api

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

The application reads configuration from environment variables. If you use
a `.env` file, export its values before starting the service, for example:

```bash
set -a
source .env
set +a
```

**Important:** `VLLM_MODEL` must exactly match the model ID returned by:

```bash
curl http://192.168.1.31:8000/v1/models
```

## Run

From the project root:

```bash
python3 main.py
```

Swagger UI:

```text
http://192.168.1.31:8001/docs
```

## Test

```bash
curl -X POST \
  http://127.0.0.1:8001/ocr \
  -H 'accept: application/json' \
  -F 'file=@img3.jpg;type=image/jpeg'
```

Health check:

```bash
curl http://127.0.0.1:8001/health
```

Example response:

```json
{
  "plate_number": "WB24AP0408",
  "state_code": "WB",
  "state_code_valid": true,
  "state_code_correction": null,
  "raw": "WB24AP0408",
  "preprocessed_retry": false,
  "elapsed_ms": 95
}
```

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `VLLM_URL` | `http://192.168.1.31:8000` | vLLM base URL |
| `VLLM_MODEL` | `PaddlePaddle/PaddleOCR-VL-1.6` | Exact served model ID |
| `VLLM_TIMEOUT` | `60` | Inference request timeout in seconds |
| `HEALTH_TIMEOUT` | `5` | Backend health timeout in seconds |
| `MAX_UPLOAD_MB` | `10` | Maximum JPEG upload size |
| `PREPROCESS_THRESHOLD` | `130` | HSV brightness threshold |
| `PLATE_PROMPT` | Strict plate-reading prompt | Prompt sent to the VLM |

## Module responsibilities

- `config.py`: environment-based configuration.
- `state_codes.py`: valid Indian state/UT codes and unambiguous prefix repair.
- `plate_cleaner.py`: raw OCR cleanup, repetition-loop detection and state-code evaluation.
- `preprocessing.py`: black-only image generation.
- `inference.py`: vLLM HTTP request and backend health check.
- `ocr_service.py`: two-pass OCR orchestration and upload validation.
- `api/routes.py`: FastAPI `/health` and `/ocr` endpoints.
- `main.py`: application creation and shared async HTTP client lifecycle.

## Notes

- The API response fields are retained from the original implementation.
- The retry policy is also retained: retry only when `state_code_valid` is false.
- This version reuses one `httpx.AsyncClient` for connection pooling.
- `state_code_valid` validates the state prefix; it does **not** guarantee that
  the complete registration number follows every Indian registration format.
- The API currently does not return an OCR confidence score.
