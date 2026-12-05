import json
import urllib.error

import pytest

from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.xai_voice_catalog import (
    XAI_TTS_VOICES_URL,
    XaiVoiceCatalog,
)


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
        return _ResponseBody(body)

    monkeypatch.setattr(
        "video_voice_replacer.xai_voice_catalog.urllib.request.urlopen",
        succeed,
    )
    catalog = XaiVoiceCatalog(api_key="test-key")

    listed = catalog.list_voices()

    pairs = []
    for voice in listed:
        pairs.append((voice.voice_id, voice.name))
    assert seen["url"] == XAI_TTS_VOICES_URL
    assert seen["url"] == "https://api.x.ai/v1/tts/voices"
    assert seen["method"] == "GET"
    assert seen["authorization"] == "Bearer test-key"
    assert pairs == [("eve", "Eve"), ("rex", "Rex")]


def test_catalog_rejected_key(monkeypatch):
    codes = [401, 403]
    for code in codes:
        def reject(request, timeout=None, status_code=code):
            raise urllib.error.HTTPError(
                request.full_url,
                status_code,
                "denied",
                None,
                None,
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


class _ResponseBody:
    def __init__(self, body):
        self.body = body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False
