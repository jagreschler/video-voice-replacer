from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.events import EVENT_VOICE_SAMPLED, EventBus
from video_voice_replacer.listed_voice import ListedVoice
from video_voice_replacer.mock_speech_client import MockSpeechClient
from video_voice_replacer.sample_voices import SampleVoices


def test_each_new_sample_publishes_an_event(tmp_path):
    factory = _RecordingFactory()
    events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICE_SAMPLED, events.append)
    command = _command(
        tmp_path,
        factory=factory,
        event_bus=event_bus,
        accepted=True,
    )

    result = command.call()

    eve_path = tmp_path / "eve.wav"
    ara_path = tmp_path / "ara.wav"
    assert eve_path.is_file()
    assert ara_path.is_file()
    assert factory.voice_ids == ["eve", "ara"]
    assert factory.client.texts == ["Hi", "Hi"]
    assert result.written_voice_ids == ["eve", "ara"]
    assert result.failed_voice_ids == []
    assert events[0]["voice_id"] == "eve"
    assert events[0]["output_path"] == str(eve_path)
    assert events[1]["voice_id"] == "ara"
    assert events[1]["output_path"] == str(ara_path)


def test_cancel_writes_nothing_and_publishes_nothing(tmp_path):
    factory = _RecordingFactory()
    events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICE_SAMPLED, events.append)
    command = _command(
        tmp_path,
        factory=factory,
        event_bus=event_bus,
        accepted=False,
    )

    result = command.call()

    assert result is None
    assert factory.voice_ids == []
    assert events == []
    assert list(tmp_path.glob("*.wav")) == []


def test_a_failed_voice_is_skipped_and_the_other_is_kept(tmp_path):
    factory = _RecordingFactory(failures={"ara": "voice ara is down"})
    events = []
    failures = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICE_SAMPLED, events.append)
    command = _command(
        tmp_path,
        factory=factory,
        event_bus=event_bus,
        accepted=True,
        failures=failures,
    )

    result = command.call()

    assert (tmp_path / "eve.wav").is_file()
    assert not (tmp_path / "ara.wav").exists()
    assert result.written_voice_ids == ["eve"]
    assert result.failed_voice_ids == ["ara"]
    assert len(events) == 1
    assert events[0]["voice_id"] == "eve"
    assert failures == [("ara", "voice ara is down")]


def _command(output_directory, *, factory, event_bus, accepted, failures=None):
    recorded_failures = []
    if failures is not None:
        recorded_failures = failures

    def confirmer(*, voice_count, character_count, estimated_dollars):
        return accepted

    def report_saved(*, voice_id):
        return None

    def report_failed(*, voice_id, message):
        recorded_failures.append((voice_id, message))

    voices = [
        ListedVoice(voice_id="eve", name="Eve"),
        ListedVoice(voice_id="ara", name="Ara"),
    ]
    command = SampleVoices(
        catalog=_Catalog(voices),
        event_bus=event_bus,
        speech_client_factory=factory,
        confirmer=confirmer,
        sample_text="Hi",
        output_directory=output_directory,
        force=False,
        report_saved_voice=report_saved,
        report_failed_voice=report_failed,
    )
    return command


class _Catalog:
    def __init__(self, voices):
        self.voices = voices

    def list_voices(self):
        return self.voices


class _RecordingFactory:
    def __init__(self, failures=None):
        self.voice_ids = []
        self.failures = {}
        if failures is not None:
            self.failures = failures
        self.client = MockSpeechClient(duration_seconds=0.01)

    def call(self, voice_id):
        self.voice_ids.append(voice_id)
        message = self.failures.get(voice_id)
        if message is not None:
            raise SpeechFailed(message)
        return self.client
