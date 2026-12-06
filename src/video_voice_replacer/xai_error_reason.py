import json

REASON_LIMIT = 200


def read_error_reason(error):
    text = _response_text(error)
    reason = _reason_from_text(text)
    line = _one_line(reason)
    if len(line) <= REASON_LIMIT:
        return line
    shortened = line[:REASON_LIMIT]
    shortened = shortened.rstrip()
    return shortened


def _response_text(error):
    try:
        raw = error.read()
    except OSError:
        return ""
    if not isinstance(raw, bytes):
        return ""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return ""
    stripped = text.strip()
    return stripped


def _reason_from_text(text):
    if text == "":
        return ""
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return text
    if not isinstance(payload, dict):
        return text
    field = _reason_field(payload)
    if field == "":
        return text
    return field


def _reason_field(payload):
    error_value = payload.get("error")
    if isinstance(error_value, str):
        stripped = error_value.strip()
        if stripped != "":
            return stripped
    if isinstance(error_value, dict):
        message = error_value.get("message")
        if isinstance(message, str):
            stripped = message.strip()
            if stripped != "":
                return stripped
    message = payload.get("message")
    if isinstance(message, str):
        stripped = message.strip()
        if stripped != "":
            return stripped
    return ""


def _one_line(text):
    pieces = text.split()
    line = " ".join(pieces)
    return line
