import io
import json
import urllib.error

import pytest

from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.xai_speech_client import XaiSpeechClient


def test_http_error_shows_the_body_for_400_and_404(monkeypatch):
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
        assert message == f"xAI text-to-speech failed ({code}): unknown voice id"


def test_http_error_without_a_body_has_no_reason(monkeypatch):
    def reject(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url,
            400,
            "Bad Request",
            None,
            None,
        )

    monkeypatch.setattr(
        "video_voice_replacer.xai_speech_client.urllib.request.urlopen",
        reject,
    )
    client = XaiSpeechClient(api_key="test-key")

    with pytest.raises(SpeechFailed) as caught:
        client.synthesize("hello")

    assert str(caught.value) == "xAI text-to-speech failed (400)."


def test_http_error_includes_a_short_reason(monkeypatch):
    bodies = [
        b'{"error": "text must not be empty"}',
        b'{"message": "text must not be empty"}',
        b'{"error": {"message": "text must not be empty"}}',
        b"text must not be empty",
        b'{"error": "text   must\\nnot be empty"}',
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
