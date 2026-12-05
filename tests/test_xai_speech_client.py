import json
import urllib.error

import pytest

from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.xai_speech_client import (
    XAI_TTS_URL,
    XaiSpeechClient,
)


def test_http_failure_becomes_speech_failed(monkeypatch):
    seen = {}

    def reject(request, timeout=None):
        seen["url"] = request.full_url
        seen["authorization"] = request.get_header("Authorization")
        payload_text = request.data.decode("utf-8")
        seen["payload"] = json.loads(payload_text)
        raise urllib.error.HTTPError(
            request.full_url,
            401,
            "Unauthorized",
            None,
            None,
        )

    monkeypatch.setattr(
        "video_voice_replacer.xai_speech_client.urllib.request.urlopen",
        reject,
    )
    client = XaiSpeechClient(api_key="test-key")

    with pytest.raises(SpeechFailed, match="rejected the API key"):
        client.synthesize("hello")

    payload = seen["payload"]
    output_format = payload["output_format"]
    assert seen["url"] == XAI_TTS_URL
    assert seen["authorization"] == "Bearer test-key"
    assert payload["text"] == "hello"
    assert payload["voice_id"] == "eve"
    assert payload["language"] == "en"
    assert output_format["codec"] == "wav"
    assert "model" not in payload


def test_synthesize_sends_the_chosen_voice(monkeypatch):
    seen = {}
    wav_bytes = b"RIFF-voice"

    def capture(request, timeout=None):
        payload_text = request.data.decode("utf-8")
        seen["payload"] = json.loads(payload_text)
        return _ResponseBody(wav_bytes)

    monkeypatch.setattr(
        "video_voice_replacer.xai_speech_client.urllib.request.urlopen",
        capture,
    )
    client = XaiSpeechClient(api_key="test-key", voice_id="Eve")

    returned = client.synthesize("hello")

    assert seen["payload"]["voice_id"] == "Eve"
    assert returned == wav_bytes


def test_unknown_voice_names_the_voices_command(monkeypatch):
    def reject(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url,
            404,
            "Not Found",
            None,
            None,
        )

    monkeypatch.setattr(
        "video_voice_replacer.xai_speech_client.urllib.request.urlopen",
        reject,
    )
    client = XaiSpeechClient(api_key="test-key", voice_id="nope")

    with pytest.raises(SpeechFailed, match="video-voice-replacer voices"):
        client.synthesize("hello")


class _ResponseBody:
    def __init__(self, body):
        self.body = body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False
