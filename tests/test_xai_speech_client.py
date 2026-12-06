import io
import json
import urllib.error

import pytest

from tests.speech_response_body import SpeechResponseBody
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
        return SpeechResponseBody(wav_bytes)

    monkeypatch.setattr(
        "video_voice_replacer.xai_speech_client.urllib.request.urlopen",
        capture,
    )
    client = XaiSpeechClient(api_key="test-key", voice_id="Eve")

    returned = client.synthesize("hello")

    assert seen["payload"]["voice_id"] == "Eve"
    assert returned == wav_bytes


def test_unknown_voice_names_the_voices_command(monkeypatch):
    codes = [400, 404]
    for code in codes:
        def reject(request, timeout=None, status_code=code):
            body = io.BytesIO(b'{"error": "unknown voice id"}')
            raise urllib.error.HTTPError(
                request.full_url,
                status_code,
                "bad voice",
                None,
                body,
            )

        monkeypatch.setattr(
            "video_voice_replacer.xai_speech_client.urllib.request.urlopen",
            reject,
        )
        client = XaiSpeechClient(api_key="test-key", voice_id="nope")

        with pytest.raises(SpeechFailed) as caught:
            client.synthesize("hello")

        message = str(caught.value)
        assert message == (
            "Unknown voice. Run video-voice-replacer voices to see the choices."
        )


def test_status_alone_does_not_mean_an_unknown_voice(monkeypatch):
    def reject(request, timeout=None):
        body = io.BytesIO(b'{"message": "missing file"}')
        raise urllib.error.HTTPError(
            request.full_url,
            404,
            "Not Found",
            None,
            body,
        )

    monkeypatch.setattr(
        "video_voice_replacer.xai_speech_client.urllib.request.urlopen",
        reject,
    )
    client = XaiSpeechClient(api_key="test-key", voice_id="nope")

    with pytest.raises(SpeechFailed) as caught:
        client.synthesize("hello")

    message = str(caught.value)
    assert message == "xAI text-to-speech failed (404): missing file"
    assert "voices" not in message


def test_http_error_includes_a_short_reason(monkeypatch):
    bodies = [
        b'{"error": "text must not be empty"}',
        b'{"message": "text must not be empty"}',
        b'{"error": {"message": "text must not be empty"}}',
        b"text must not be empty",
    ]
    for body in bodies:
        def reject(request, timeout=None, payload=body):
            stream = io.BytesIO(payload)
            raise urllib.error.HTTPError(
                request.full_url,
                400,
                "Bad Request",
                None,
                stream,
            )

        monkeypatch.setattr(
            "video_voice_replacer.xai_speech_client.urllib.request.urlopen",
            reject,
        )
        client = XaiSpeechClient(api_key="test-key")

        with pytest.raises(SpeechFailed) as caught:
            client.synthesize("hello")

        message = str(caught.value)
        assert message == "xAI text-to-speech failed (400): text must not be empty"


def test_http_error_reason_is_trimmed(monkeypatch):
    reason = "x" * 240

    def reject(request, timeout=None):
        payload = json.dumps({"error": reason}).encode("utf-8")
        stream = io.BytesIO(payload)
        raise urllib.error.HTTPError(
            request.full_url,
            400,
            "Bad Request",
            None,
            stream,
        )

    monkeypatch.setattr(
        "video_voice_replacer.xai_speech_client.urllib.request.urlopen",
        reject,
    )
    client = XaiSpeechClient(api_key="test-key")

    with pytest.raises(SpeechFailed) as caught:
        client.synthesize("hello")

    message = str(caught.value)
    prefix = "xAI text-to-speech failed (400): "
    assert message.startswith(prefix)
    detail = message[len(prefix):]
    assert detail == "x" * 200
    assert len(detail) == 200


def test_a_rejected_key_keeps_its_message_when_the_body_has_text(monkeypatch):
    def reject(request, timeout=None):
        body = io.BytesIO(b'{"error": "unknown voice"}')
        raise urllib.error.HTTPError(
            request.full_url,
            401,
            "Unauthorized",
            None,
            body,
        )

    monkeypatch.setattr(
        "video_voice_replacer.xai_speech_client.urllib.request.urlopen",
        reject,
    )
    client = XaiSpeechClient(api_key="test-key")

    with pytest.raises(SpeechFailed) as caught:
        client.synthesize("hello")

    assert str(caught.value) == "xAI rejected the API key."
