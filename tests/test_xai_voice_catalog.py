import io
import json
import urllib.error

import pytest

from tests.speech_response_body import SpeechResponseBody
from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.xai_voice_catalog import XaiVoiceCatalog


def test_catalog_reads_each_voice(monkeypatch):
    voices = [
        {"voice_id": "eve", "name": "Eve"},
        {"voice_id": "rex", "name": "Rex"},
    ]
    seen = {}

    def succeed(request, timeout=None):
        seen["url"] = request.full_url
        seen["method"] = request.get_method()
        seen["authorization"] = request.get_header("Authorization")
        body = json.dumps({"voices": voices}).encode("utf-8")
        return SpeechResponseBody(body)

    monkeypatch.setattr(
        "video_voice_replacer.xai_voice_catalog.urllib.request.urlopen",
        succeed,
    )
    catalog = XaiVoiceCatalog(api_key="test-key")

    listed = catalog.list_voices()

    pairs = []
    for voice in listed:
        pairs.append((voice.voice_id, voice.name))
    assert seen["url"] == "https://api.x.ai/v1/tts/voices"
    assert seen["method"] == "GET"
    assert seen["authorization"] == "Bearer test-key"
    assert pairs == [("eve", "Eve"), ("rex", "Rex")]


def test_catalog_rejected_key(monkeypatch):
    codes = [401, 403]
    for code in codes:
        def reject(request, timeout=None, status_code=code):
            body = io.BytesIO(b'{"error": "nope"}')
            raise urllib.error.HTTPError(
                request.full_url,
                status_code,
                "denied",
                None,
                body,
            )

        monkeypatch.setattr(
            "video_voice_replacer.xai_voice_catalog.urllib.request.urlopen",
            reject,
        )
        catalog = XaiVoiceCatalog(api_key="test-key")

        with pytest.raises(SpeechFailed, match="rejected the API key"):
            catalog.list_voices()


def test_catalog_network_failure(monkeypatch):
    def offline(request, timeout=None):
        raise urllib.error.URLError("network down")

    monkeypatch.setattr(
        "video_voice_replacer.xai_voice_catalog.urllib.request.urlopen",
        offline,
    )
    catalog = XaiVoiceCatalog(api_key="test-key")

    with pytest.raises(SpeechFailed, match="Could not reach xAI"):
        catalog.list_voices()


def test_catalog_http_error_includes_the_reason(monkeypatch):
    def reject(request, timeout=None):
        body = io.BytesIO(b'{"message": "try again"}')
        raise urllib.error.HTTPError(
            request.full_url,
            500,
            "error",
            None,
            body,
        )

    monkeypatch.setattr(
        "video_voice_replacer.xai_voice_catalog.urllib.request.urlopen",
        reject,
    )
    catalog = XaiVoiceCatalog(api_key="test-key")

    with pytest.raises(SpeechFailed) as caught:
        catalog.list_voices()

    assert str(caught.value) == "Could not list xAI voices (500): try again"
