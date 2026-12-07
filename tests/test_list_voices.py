import pytest

from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.events import EVENT_VOICES_LISTED, EventBus
from video_voice_replacer.list_voices import ListVoices
from video_voice_replacer.listed_voice import ListedVoice


def test_list_voices_returns_each_voice_from_the_catalog():
    voices = [
        ListedVoice(voice_id="eve", name="Eve"),
        ListedVoice(voice_id="ara", name="Ara"),
    ]
    catalog = _PreparedCatalog(voices)
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICES_LISTED, received_events.append)
    command = ListVoices(catalog=catalog, event_bus=event_bus)

    listing = command.call()

    assert listing.voices == voices
    assert listing.custom_list_note is None
    assert catalog.calls == 1
    assert len(received_events) == 1
    event_details = received_events[0]
    assert event_details["voice_ids"] == ["eve", "ara"]


def test_list_voices_publishes_nothing_when_the_catalog_fails():
    catalog = _BrokenCatalog()
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICES_LISTED, received_events.append)
    command = ListVoices(catalog=catalog, event_bus=event_bus)

    with pytest.raises(SpeechFailed, match="rejected the API key"):
        command.call()

    assert catalog.calls == 1
    assert received_events == []


class _PreparedCatalog:
    def __init__(self, voices):
        self.voices = voices
        self.calls = 0

    def list_voices(self):
        self.calls = self.calls + 1
        return self.voices

    def list_custom_voices(self):
        return []


class _BrokenCatalog:
    def __init__(self):
        self.calls = 0

    def list_voices(self):
        self.calls = self.calls + 1
        raise SpeechFailed("xAI rejected the API key.")
