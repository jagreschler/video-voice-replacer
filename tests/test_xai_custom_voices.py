import urllib.request

import pytest

from tests.speech_response_body import SpeechResponseBody
from tests.voice_sample_server import custom_http_error, install_catalog_api
from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.xai_voice_catalog import XaiVoiceCatalog

CUSTOM_VOICES_URL = "https://api.x.ai/v1/custom-voices"


def test_catalog_reads_a_custom_voice(monkeypatch):
    custom = {
        "voice_id": "nlbqfwie",
        "name": "Friendly Narrator",
        "description": "Warm, conversational tone for narration.",
        "gender": "female",
        "accent": "American",
        "age": "young",
        "language": "en",
        "use_case": "narration",
        "tone": "warm",
        "created_at": "2026-04-26T18:56:34.872993+00:00",
    }
    seen = install_catalog_api(
        monkeypatch,
        voices=[{"voice_id": "eve", "name": "Eve"}],
        custom_voices=[custom],
    )
    catalog = XaiVoiceCatalog(api_key="test-key")

    listed = catalog.list_custom_voices()

    pairs = []
    for voice in listed:
        pairs.append((voice.voice_id, voice.name))
    custom_calls = []
    for call in seen["calls"]:
        if call["url"].startswith(CUSTOM_VOICES_URL):
            custom_calls.append(call)
    assert pairs == [("nlbqfwie", "Friendly Narrator")]
    assert len(custom_calls) == 1
    assert custom_calls[0]["url"] == CUSTOM_VOICES_URL
    assert custom_calls[0]["method"] == "GET"
    assert custom_calls[0]["authorization"] == "Bearer test-key"


def test_catalog_reads_every_custom_voice_page(monkeypatch):
    seen = install_catalog_api(
        monkeypatch,
        voices=[],
        custom_pages=[
            [{"voice_id": "nlbqfwie", "name": "Friendly Narrator"}],
            [{"voice_id": "abc123xy", "name": "Second"}],
        ],
    )
    catalog = XaiVoiceCatalog(api_key="test-key")

    listed = catalog.list_custom_voices()

    pairs = []
    for voice in listed:
        pairs.append((voice.voice_id, voice.name))
    urls = []
    for call in seen["calls"]:
        urls.append(call["url"])
    assert pairs == [
        ("nlbqfwie", "Friendly Narrator"),
        ("abc123xy", "Second"),
    ]
    assert urls[0] == CUSTOM_VOICES_URL
    assert "pagination_token=page-2" in urls[1]


def test_a_repeated_page_token_returns_each_voice_once(monkeypatch):
    seen = install_catalog_api(
        monkeypatch,
        voices=[],
        custom_voices=[
            {"voice_id": "nlbqfwie", "name": "Friendly Narrator"},
            {"voice_id": "abc123xy", "name": "Second"},
        ],
        repeat_token="again",
    )
    catalog = XaiVoiceCatalog(api_key="test-key")

    listed = catalog.list_custom_voices()

    ids = []
    for voice in listed:
        ids.append(voice.voice_id)
    assert ids == ["nlbqfwie", "abc123xy"]
    assert len(seen["calls"]) == 2
    assert "pagination_token=again" in seen["calls"][1]["url"]


def test_builtin_list_does_not_request_custom_voices(monkeypatch):
    seen = install_catalog_api(
        monkeypatch,
        voices=[{"voice_id": "eve", "name": "Eve"}],
        custom_voices=[{"voice_id": "nlbqfwie", "name": "Friendly Narrator"}],
    )
    catalog = XaiVoiceCatalog(api_key="test-key")

    listed = catalog.list_voices()

    urls = []
    for call in seen["calls"]:
        urls.append(call["url"])
    assert urls == ["https://api.x.ai/v1/tts/voices"]
    assert listed[0].voice_id == "eve"


def test_no_custom_voices_returns_an_empty_list(monkeypatch):
    install_catalog_api(
        monkeypatch,
        voices=[{"voice_id": "eve", "name": "Eve"}],
        custom_voices=[],
    )
    catalog = XaiVoiceCatalog(api_key="test-key")

    listed = catalog.list_custom_voices()

    assert listed == []


def test_custom_voice_http_error_raises(monkeypatch):
    install_catalog_api(
        monkeypatch,
        voices=[{"voice_id": "eve", "name": "Eve"}],
        custom_error=custom_http_error(500, b'{"message": "try again"}'),
    )
    catalog = XaiVoiceCatalog(api_key="test-key")

    with pytest.raises(SpeechFailed) as caught:
        catalog.list_custom_voices()

    assert str(caught.value) == "Could not list xAI voices (500): try again"


def test_unreadable_custom_list_raises(monkeypatch):
    def respond(request, timeout=None):
        return SpeechResponseBody(b"this is not json")

    monkeypatch.setattr(urllib.request, "urlopen", respond)
    catalog = XaiVoiceCatalog(api_key="test-key")

    with pytest.raises(SpeechFailed, match="couldn't read"):
        catalog.list_custom_voices()
