import wave

from tests.audio_probe import constant_wav_bytes
from tests.test_wav_file import unknown_length_wav
from video_voice_replacer.events import (
    EVENT_VOICE_SAMPLE_FAILED,
    EVENT_VOICE_SAMPLE_SKIPPED,
    EventBus,
)
from video_voice_replacer.listed_voice import ListedVoice
from video_voice_replacer.sample_voices import SampleVoices


def test_a_streamed_sample_is_saved_with_its_real_length(tmp_path):
    real_frame_count = 100
    sample_rate = 24000
    wav_bytes = constant_wav_bytes(
        1000,
        frame_count=real_frame_count,
        sample_rate=sample_rate,
    )
    streamed_wav = unknown_length_wav(wav_bytes)
    command = SampleVoices(
        catalog=_Catalog([ListedVoice(voice_id="eve", name="Eve")]),
        event_bus=EventBus(),
        speech_client_factory=_StreamedFactory(streamed_wav),
        confirmer=_accept,
        sample_text="Hi",
        output_directory=tmp_path,
        force=False,
    )

    command.call()

    sample_path = tmp_path / "eve.wav"
    wav_file = wave.open(str(sample_path), "rb")
    try:
        frame_count = wav_file.getnframes()
    finally:
        wav_file.close()
    assert frame_count == real_frame_count


def test_a_saved_sample_publishes_a_skipped_event(tmp_path):
    eve_path = tmp_path / "eve.wav"
    eve_path.write_bytes(b"keep")
    skipped = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICE_SAMPLE_SKIPPED, skipped.append)
    command = SampleVoices(
        catalog=_Catalog([ListedVoice(voice_id="eve", name="Eve")]),
        event_bus=event_bus,
        speech_client_factory=_StreamedFactory(b"unused"),
        confirmer=_accept,
        sample_text="Hi",
        output_directory=tmp_path,
        force=False,
    )

    result = command.call()

    assert result.written_voice_ids == []
    assert eve_path.read_bytes() == b"keep"
    assert skipped == [{"voice_id": "eve", "output_path": str(eve_path)}]


def test_unreadable_audio_fails_that_voice_and_keeps_the_others(tmp_path):
    good_wav = constant_wav_bytes(1000, frame_count=40, sample_rate=24000)
    failed = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VOICE_SAMPLE_FAILED, failed.append)
    command = SampleVoices(
        catalog=_Catalog(
            [
                ListedVoice(voice_id="eve", name="Eve"),
                ListedVoice(voice_id="ara", name="Ara"),
            ]
        ),
        event_bus=event_bus,
        speech_client_factory=_BytesByVoice({"eve": good_wav, "ara": b""}),
        confirmer=_accept,
        sample_text="Hi",
        output_directory=tmp_path,
        force=False,
    )

    result = command.call()

    assert (tmp_path / "eve.wav").is_file()
    assert not (tmp_path / "ara.wav").exists()
    assert result.written_voice_ids == ["eve"]
    assert result.failed_voice_ids == ["ara"]
    assert failed == [
        {
            "voice_id": "ara",
            "message": "xAI sent back audio I couldn't read.",
        }
    ]


def _accept(*, voice_count, character_count, estimated_dollars):
    return True


class _Catalog:
    def __init__(self, voices):
        self.voices = voices

    def list_voices(self):
        return self.voices


class _StreamedFactory:
    def __init__(self, wav_bytes):
        self.wav_bytes = wav_bytes

    def call(self, voice_id):
        return _StreamedClient(self.wav_bytes)


class _BytesByVoice:
    def __init__(self, wavs):
        self.wavs = wavs

    def call(self, voice_id):
        return _StreamedClient(self.wavs[voice_id])


class _StreamedClient:
    def __init__(self, wav_bytes):
        self.wav_bytes = wav_bytes

    def synthesize(self, text):
        return self.wav_bytes
