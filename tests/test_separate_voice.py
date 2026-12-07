import pytest

from tests.audio_probe import constant_wav_bytes, read_samples
from video_voice_replacer.errors import (
    AudioUnreadable,
    OutputMatchesInput,
    VoiceSeparationFailed,
)
from video_voice_replacer.events import EVENT_VOICE_SEPARATED, EventBus
from video_voice_replacer.separate_voice import SeparateVoice
from video_voice_replacer.separated_stems import SeparatedStems


class PreparedSeparator:
    def __init__(self, stems):
        self.stems = stems
        self.audio_paths = []

    def separate(self, audio_path):
        self.audio_paths.append(audio_path)
        return self.stems


class BrokenSeparator:
    def __init__(self, error):
        self.error = error
        self.audio_paths = []

    def separate(self, audio_path):
        self.audio_paths.append(audio_path)
        raise self.error


def test_call_writes_the_voice_and_the_background(speech_audio, tmp_path):
    voice_wav = constant_wav_bytes(1000)
    background_wav = constant_wav_bytes(4000)
    stems = SeparatedStems(voice_wav=voice_wav, background_wav=background_wav)
    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "background.wav"
    received_events = []
    event_bus = EventBus()

    def remember(details):
        assert voice_path.is_file()
        assert background_path.is_file()
        received_events.append(details)

    event_bus.subscribe(EVENT_VOICE_SEPARATED, remember)
    separator = PreparedSeparator(stems)
    command = SeparateVoice(
        audio_path=speech_audio,
        voice_path=voice_path,
        background_path=background_path,
        event_bus=event_bus,
        separator=separator,
    )

    command.call()

    voice_samples, voice_rate = read_samples(voice_path)
    background_samples, background_rate = read_samples(background_path)
    assert voice_samples[0] == 1000
    assert background_samples[0] == 4000
    assert voice_rate == 16000
    assert background_rate == 16000
    assert voice_path.read_bytes() != background_path.read_bytes()
    assert len(received_events) == 1
    event_details = received_events[0]
    assert event_details["audio_path"] == str(speech_audio)
    assert event_details["voice_path"] == str(voice_path)
    assert event_details["background_path"] == str(background_path)
    assert separator.audio_paths == [str(speech_audio)]


def test_call_rejects_a_missing_audio_file(tmp_path):
    audio_path = tmp_path / "missing.wav"
    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "background.wav"
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICE_SEPARATED, received_events.append)
    separator = BrokenSeparator(RuntimeError("should not run"))
    command = SeparateVoice(
        audio_path=audio_path,
        voice_path=voice_path,
        background_path=background_path,
        event_bus=event_bus,
        separator=separator,
    )

    with pytest.raises(AudioUnreadable, match="does not exist"):
        command.call()

    assert separator.audio_paths == []
    assert not voice_path.exists()
    assert not background_path.exists()
    assert received_events == []


def test_call_rejects_an_unreadable_audio_file(speech_audio, tmp_path):
    speech_audio.chmod(0)
    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "background.wav"
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICE_SEPARATED, received_events.append)
    separator = PreparedSeparator(
        SeparatedStems(voice_wav=b"voice", background_wav=b"background")
    )
    command = SeparateVoice(
        audio_path=speech_audio,
        voice_path=voice_path,
        background_path=background_path,
        event_bus=event_bus,
        separator=separator,
    )

    with pytest.raises(AudioUnreadable, match="Could not read"):
        command.call()

    assert separator.audio_paths == []
    assert not voice_path.exists()
    assert not background_path.exists()
    assert received_events == []


def test_call_rejects_audio_the_separator_cannot_read(speech_audio, tmp_path):
    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "background.wav"
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICE_SEPARATED, received_events.append)
    separator = BrokenSeparator(
        AudioUnreadable(f"Could not read this audio file: {speech_audio}")
    )
    command = SeparateVoice(
        audio_path=speech_audio,
        voice_path=voice_path,
        background_path=background_path,
        event_bus=event_bus,
        separator=separator,
    )

    with pytest.raises(AudioUnreadable, match="Could not read"):
        command.call()

    assert not voice_path.exists()
    assert not background_path.exists()
    assert received_events == []


def test_call_reports_a_separation_failure_and_writes_nothing(speech_audio, tmp_path):
    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "background.wav"
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICE_SEPARATED, received_events.append)
    separator = BrokenSeparator(RuntimeError("out of memory"))
    command = SeparateVoice(
        audio_path=speech_audio,
        voice_path=voice_path,
        background_path=background_path,
        event_bus=event_bus,
        separator=separator,
    )

    with pytest.raises(VoiceSeparationFailed, match="out of memory") as raised:
        command.call()

    message = str(raised.value)
    assert str(speech_audio) in message
    assert "Could not read" not in message
    assert not voice_path.exists()
    assert not background_path.exists()
    assert received_events == []


def test_call_removes_a_partial_voice_file_when_the_background_cannot_be_written(
    speech_audio, tmp_path
):
    voice_wav = constant_wav_bytes(1000)
    background_wav = constant_wav_bytes(4000)
    stems = SeparatedStems(voice_wav=voice_wav, background_wav=background_wav)
    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "missing-folder" / "background.wav"
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICE_SEPARATED, received_events.append)
    command = SeparateVoice(
        audio_path=speech_audio,
        voice_path=voice_path,
        background_path=background_path,
        event_bus=event_bus,
        separator=PreparedSeparator(stems),
    )

    with pytest.raises(VoiceSeparationFailed, match="Could not separate"):
        command.call()

    assert not voice_path.exists()
    assert not background_path.exists()
    assert received_events == []


def test_call_rejects_one_path_for_the_voice_and_the_background(speech_audio, tmp_path):
    output_path = tmp_path / "both.wav"
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICE_SEPARATED, received_events.append)
    separator = PreparedSeparator(
        SeparatedStems(voice_wav=b"voice", background_wav=b"background")
    )
    command = SeparateVoice(
        audio_path=speech_audio,
        voice_path=output_path,
        background_path=output_path,
        event_bus=event_bus,
        separator=separator,
    )

    with pytest.raises(OutputMatchesInput, match="same path"):
        command.call()

    assert separator.audio_paths == []
    assert not output_path.exists()
    assert received_events == []


def test_call_rejects_a_background_file_that_replaces_the_input(speech_audio, tmp_path):
    voice_path = tmp_path / "voice.wav"
    original_bytes = speech_audio.read_bytes()
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICE_SEPARATED, received_events.append)
    separator = PreparedSeparator(
        SeparatedStems(voice_wav=b"voice", background_wav=b"background")
    )
    command = SeparateVoice(
        audio_path=speech_audio,
        voice_path=voice_path,
        background_path=speech_audio,
        event_bus=event_bus,
        separator=separator,
    )

    with pytest.raises(OutputMatchesInput, match="same as the input"):
        command.call()

    assert separator.audio_paths == []
    assert speech_audio.read_bytes() == original_bytes
    assert not voice_path.exists()
    assert received_events == []


def test_call_rejects_a_voice_file_that_replaces_the_input(speech_audio, tmp_path):
    background_path = tmp_path / "background.wav"
    original_bytes = speech_audio.read_bytes()
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICE_SEPARATED, received_events.append)
    separator = PreparedSeparator(
        SeparatedStems(voice_wav=b"voice", background_wav=b"background")
    )
    command = SeparateVoice(
        audio_path=speech_audio,
        voice_path=speech_audio,
        background_path=background_path,
        event_bus=event_bus,
        separator=separator,
    )

    with pytest.raises(OutputMatchesInput, match="same as the input"):
        command.call()

    assert separator.audio_paths == []
    assert speech_audio.read_bytes() == original_bytes
    assert not background_path.exists()
    assert received_events == []
