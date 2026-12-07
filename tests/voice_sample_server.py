import io
import json
import urllib.error
import urllib.request

from tests.speech_response_body import SpeechResponseBody
from video_voice_replacer.mock_speech_client import MockSpeechClient

BUILTIN_VOICES_URL = "https://api.x.ai/v1/tts/voices"
CUSTOM_VOICES_URL = "https://api.x.ai/v1/custom-voices"

LISTED_VOICES = [
    {"voice_id": "eve", "name": "Eve"},
    {"voice_id": "ara", "name": "Ara"},
]


def forbid_xai(monkeypatch):
    def explode(request, timeout=None):
        raise AssertionError("called xAI")

    monkeypatch.setattr(urllib.request, "urlopen", explode)


def forbid_cost_prompt(monkeypatch):
    def explode():
        raise AssertionError("prompted")

    monkeypatch.setattr("builtins.input", explode)


def install_voice_api(monkeypatch, posts, speak=None):
    wav_bytes = MockSpeechClient(duration_seconds=0.01).synthesize("Hi")

    def respond(request, timeout=None):
        if request.full_url.endswith("/voices"):
            body = json.dumps({"voices": LISTED_VOICES}).encode("utf-8")
            return SpeechResponseBody(body)
        if speak is not None:
            return speak(request)
        payload = json.loads(request.data.decode("utf-8"))
        posts.append(payload)
        return SpeechResponseBody(wav_bytes)

    monkeypatch.setattr(urllib.request, "urlopen", respond)


def install_catalog_api(
    monkeypatch,
    *,
    voices,
    custom_voices=None,
    custom_pages=None,
    custom_error=None,
    repeat_token=None,
):
    pages = custom_pages
    if pages is None:
        if custom_voices is None:
            custom_voices = []
        pages = [custom_voices]
    seen = {"calls": []}

    def respond(request, timeout=None):
        call = {
            "url": request.full_url,
            "method": request.get_method(),
            "authorization": request.get_header("Authorization"),
        }
        seen["calls"].append(call)
        pieces = request.full_url.split("?", 1)
        path = pieces[0]
        if path == CUSTOM_VOICES_URL:
            if custom_error is not None:
                raise custom_error(request)
            if repeat_token is not None and len(seen["calls"]) > 2:
                raise AssertionError("pagination did not stop")
            page = pages[0]
            token = None
            if repeat_token is not None:
                token = repeat_token
            elif "pagination_token=page-2" in request.full_url:
                page = pages[1]
            elif len(pages) > 1:
                token = "page-2"
            payload = {"voices": page, "pagination_token": token}
            body = json.dumps(payload).encode("utf-8")
            return SpeechResponseBody(body)
        if path == BUILTIN_VOICES_URL:
            body = json.dumps({"voices": voices}).encode("utf-8")
            return SpeechResponseBody(body)
        message = f"unexpected URL {request.full_url}"
        raise AssertionError(message)

    monkeypatch.setattr(urllib.request, "urlopen", respond)
    return seen


def custom_http_error(status, body):
    def raise_error(request):
        stream = io.BytesIO(body)
        error = urllib.error.HTTPError(
            request.full_url,
            status,
            "error",
            None,
            stream,
        )
        raise error

    return raise_error
