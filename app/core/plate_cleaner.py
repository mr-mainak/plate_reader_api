import re
from collections import Counter

from app.core.state_codes import normalize_state_code

# Plate-like token: starts/ends alphanumeric, allows internal spaces/dashes.
_PLATE_RE = re.compile(r"[A-Z0-9][A-Z0-9 -]{3,16}[A-Z0-9]")
# High-security plate serials can contain long digit runs, not part of registration.
_SERIAL_RE = re.compile(r"\d{6,}")
# PaddleOCR-VL may emit internal text-spotting location tokens.
_LOC_TOKEN_RE = re.compile(r"<\|LOC_\d+\|>")


def is_repetition_loop(text: str) -> bool:
    """Detect output dominated by one repeated token."""
    words = re.findall(r"[A-Z]+", _LOC_TOKEN_RE.sub("", text).upper())
    if len(words) < 10:
        return False
    return Counter(words).most_common(1)[0][1] >= 5


def clean_plate(text: str) -> str:
    """Normalize model output into a likely registration-number string."""
    if not text or not text.strip():
        return ""

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    candidates = []

    for line in lines:
        cleaned = _LOC_TOKEN_RE.sub("", line).strip("\"'`* ").rstrip(".")
        if not cleaned or cleaned.upper() == "IND" or _SERIAL_RE.search(cleaned):
            continue
        candidates.append(cleaned)

    if not candidates:
        candidates = [
            _LOC_TOKEN_RE.sub("", line).strip("\"'`* ")
            for line in lines if line.strip()
        ]

    if not candidates:
        return ""

    if len(candidates) == 1:
        match = _PLATE_RE.search(candidates[0].upper())
        return match.group(0) if match else candidates[0]

    deduped = list(dict.fromkeys(candidates))
    state_index = None

    for index, fragment in enumerate(deduped):
        code, _ = normalize_state_code(fragment[:2].upper())
        if code:
            state_index = index
            break

    if state_index is not None:
        ordered = [deduped[state_index]] + [
            fragment for index, fragment in enumerate(deduped)
            if index != state_index
        ]
        return "".join(ordered)

    return deduped[0]


def evaluate_ocr_output(raw: str) -> dict:
    """Clean model output and validate/normalize its state-code prefix."""
    plate = clean_plate(raw).upper()

    if is_repetition_loop(raw):
        plate = ""

    state_code = None
    state_code_valid = False
    correction = None

    if plate:
        prefix = plate[:2]
        code, corrected = normalize_state_code(prefix)

        if code:
            state_code = code
            state_code_valid = True
            if corrected:
                correction = {"from": prefix, "to": code}
                plate = code + plate[2:]
        else:
            state_code = prefix if len(prefix) == 2 else None

    return {
        "plate_number": plate,
        "state_code": state_code,
        "state_code_valid": state_code_valid,
        "state_code_correction": correction,
        "raw": raw,
    }
