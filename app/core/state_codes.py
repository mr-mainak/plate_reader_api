# Indian state and union-territory registration prefixes.
VALID_STATE_CODES = frozenset({
    # States
    "AP", "AR", "AS", "BR", "CG", "GA", "GJ", "HR", "HP", "JH",
    "KA", "KL", "MP", "MH", "MN", "ML", "MZ", "NL", "OD", "PB",
    "RJ", "SK", "TG", "TN", "TR", "UP", "UK", "WB", "PB-G",
    # Union Territories
    "AN", "CH", "DD", "DL", "JK", "LA", "LD", "PY",
})

_DIGIT_TO_LETTER = {
    "0": "O",
    "1": "I",
    "5": "S",
    "8": "B",
    "2": "Z",
}


def normalize_state_code(prefix: str) -> tuple[str | None, bool]:
    """
    Resolve a two-character state-code prefix.

    Returns:
        (code, False): already valid
        (code, True): uniquely repaired digit/letter confusion
        (None, False): invalid or ambiguous; never guess
    """
    if len(prefix) != 2:
        return None, False

    if prefix in VALID_STATE_CODES:
        return prefix, False

    candidates = set()
    for index, char in enumerate(prefix):
        replacement = _DIGIT_TO_LETTER.get(char)
        if replacement:
            candidate = prefix[:index] + replacement + prefix[index + 1:]
            if candidate in VALID_STATE_CODES:
                candidates.add(candidate)

    if len(candidates) == 1:
        return candidates.pop(), True

    return None, False
