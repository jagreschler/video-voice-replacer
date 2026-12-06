import json
import urllib.error
import urllib.request

from video_voice_replacer.errors import SpeechFailed

XAI_TTS_URL = "https://api.x.ai/v1/tts"
XAI_TTS_VOICE_ID = "eve"
XAI_TTS_LANGUAGE = "en"
XAI_TTS_SAMPLE_RATE = 24000
REASON_LIMIT = 200
UNKNOWN_VOICE_MESSAGE = (
    "Unknown voice. Run video-voice-replacer voices to see the choices."
)


class XaiSpeechClient:
    def __init__(self, *, api_key, voice_id=XAI_TTS_VOICE_ID):
        self.api_key = api_key
        self.voice_id = voice_id

    def synthesize(self, text):
        payload = {
            "text": text,
            "voice_id": self.voice_id,
            "language": XAI_TTS_LANGUAGE,
            "output_format": {
                "codec": "wav",
                "sample_rate": XAI_TTS_SAMPLE_RATE,
            },
        }
        payload_text = json.dumps(payload)
        body = payload_text.encode("utf-8")
        request = urllib.request.Request(
            XAI_TTS_URL,
            data=body,
            method="POST",
        )
        request.add_header("Authorization", f"Bearer {self.api_key}")
        request.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                wav_bytes = response.read()
        except urllib.error.HTTPError as error:
            raise SpeechFailed(_http_failure_message(error)) from error
        except urllib.error.URLError as error:
            raise SpeechFailed("Could not reach xAI text-to-speech.") from error
        return wav_bytes


def _http_failure_message(error):
    if error.code == 401 or error.code == 403:
        return "xAI rejected the API key."
    body = _body_text(error)
    if _unknown_voice_response(error.code, body):
        return UNKNOWN_VOICE_MESSAGE
    reason = _short_reason(body)
    reason = _trim_reason(reason)
    if reason == "":
        return f"xAI text-to-speech failed ({error.code})."
    return f"xAI text-to-speech failed ({error.code}): {reason}"


def _unknown_voice_response(code, body):
    if code != 400 and code != 404:
        return False
    unknown = _text_says_unknown_voice(body)
    return unknown


def _text_says_unknown_voice(body):
    lowered = body.casefold()
    if "voice" not in lowered:
        return False
    markers = [
        "unknown",
        "not found",
        "does not exist",
        "doesn't exist",
        "invalid",
        "unrecognized",
        "no such",
    ]
    for marker in markers:
        if marker in lowered:
            return True
    return False


def _body_text(error):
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


def _short_reason(body):
    if body == "":
        return ""
    try:
        payload = json.loads(body)
    except json.JSONDecodeError:
        line = _one_line(body)
        return line
    if not isinstance(payload, dict):
        line = _one_line(body)
        return line
    reason = _reason_field(payload)
    if reason == "":
        line = _one_line(body)
        return line
    return reason


def _reason_field(payload):
    error_value = payload.get("error")
    if isinstance(error_value, str):
        line = _field_line(error_value)
        if line != "":
            return line
    if isinstance(error_value, dict):
        message = error_value.get("message")
        if isinstance(message, str):
            line = _field_line(message)
            if line != "":
                return line
    message = payload.get("message")
    if isinstance(message, str):
        line = _field_line(message)
        if line != "":
            return line
    return ""


def _field_line(text):
    stripped = text.strip()
    if stripped == "":
        return ""
    line = _one_line(stripped)
    return line


def _one_line(text):
    pieces = text.split()
    line = " ".join(pieces)
    return line


def _trim_reason(reason):
    if len(reason) <= REASON_LIMIT:
        return reason
    shortened = reason[:REASON_LIMIT]
    shortened = shortened.rstrip()
    return shortened
