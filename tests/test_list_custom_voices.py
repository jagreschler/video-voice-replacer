from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.events import EVENT_VOICES_LISTED, EventBus
from video_voice_replacer.list_voices import ListVoices
from video_voice_replacer.listed_voice import ListedVoice


def test_listed_event_includes_a_custom_voice_id():
    eve = ListedVoice(voice_id="eve", name="Eve")
    custom = ListedVoice(voice_id="nlbqfwie", name="Friendly Narrator")
    catalog = _Catalog(voices=[eve], custom_voices=[custom])
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICES_LISTED, received_events.append)
    command = ListVoices(catalog=catalog, event_bus=event_bus)

    listing = command.call()

    assert listing.voices == [eve]
    assert listing.custom_voices == [custom]
    assert listing.custom_list_note is None
    assert catalog.custom_calls == 1
    event_details = received_events[0]
    assert event_details["voice_ids"] == ["eve", "nlbqfwie"]


def test_builtin_voices_stay_when_the_custom_list_fails():
    eve = ListedVoice(voice_id="eve", name="Eve")
    catalog = _Catalog(voices=[eve], custom_error=SpeechFailed("down"))
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICES_LISTED, received_events.append)
    command = ListVoices(catalog=catalog, event_bus=event_bus)

    listing = command.call()

    assert listing.voices == [eve]
    assert listing.custom_voices == []
    assert listing.custom_list_note == "Custom voices could not be loaded."
    event_details = received_events[0]
    assert event_details["voice_ids"] == ["eve"]


def test_an_empty_custom_list_adds_no_note():
    eve = ListedVoice(voice_id="eve", name="Eve")
    catalog = _Catalog(voices=[eve], custom_voices=[])
    event_bus = EventBus()
    command = ListVoices(catalog=catalog, event_bus=event_bus)

    listing = command.call()

    assert listing.custom_voices == []
    assert listing.custom_list_note is None


class _Catalog:
    def __init__(self, *, voices, custom_voices=None, custom_error=None):
        self.voices = voices
        self.custom_voices = custom_voices
        self.custom_error = custom_error
        self.custom_calls = 0

    def list_voices(self):
        return self.voices

    def list_custom_voices(self):
        self.custom_calls = self.custom_calls + 1
        if self.custom_error is not None:
            raise self.custom_error
        return self.custom_voices
