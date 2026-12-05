import json
import urllib.request

from tests.speech_response_body import SpeechResponseBody
from video_voice_replacer.mock_speech_client import MockSpeechClient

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
