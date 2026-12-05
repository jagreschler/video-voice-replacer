import av
import pytest

from video_voice_replacer.errors import AudioUnreadable
from video_voice_replacer.transcript_segment import TranscriptSegment
from video_voice_replacer.whisper_transcriber import WhisperTranscriber


def test_transcribe_maps_whisper_segments(monkeypatch, tmp_path):
    class WhisperSegment:
        def __init__(self, start, end, text):
            self.start = start
            self.end = end
            self.text = text

    class FakeWhisperModel:
        def __init__(self, *args, **kwargs):
            pass

        def transcribe(self, audio_path):
            segments = [
                WhisperSegment(1.25, 2.5, "  second word  "),
                WhisperSegment(0.0, 1.0, "first"),
            ]
            info = object()
            return segments, info

    monkeypatch.setattr(
        "video_voice_replacer.whisper_transcriber.WhisperModel",
        FakeWhisperModel,
    )
    audio_path = tmp_path / "speech.wav"
    audio_path.write_bytes(b"RIFF")
    transcriber = WhisperTranscriber()

    segments = transcriber.transcribe(audio_path)

    assert len(segments) == 2
    first = segments[0]
    assert isinstance(first, TranscriptSegment)
    assert first.start == 1.25
    assert first.end == 2.5
    assert first.text == "second word"
    second = segments[1]
    assert isinstance(second, TranscriptSegment)
    assert second.start == 0.0
    assert second.end == 1.0
    assert second.text == "first"


def test_transcribe_reports_audio_the_model_cannot_decode(monkeypatch, tmp_path):
    class FakeWhisperModel:
        def __init__(self, *args, **kwargs):
            pass

        def transcribe(self, audio_path):
            raise av.error.InvalidDataError(
                1094995529,
                "Invalid data found when processing input",
            )

    monkeypatch.setattr(
        "video_voice_replacer.whisper_transcriber.WhisperModel",
        FakeWhisperModel,
    )
    audio_path = tmp_path / "notes.txt"
    audio_path.write_text("not audio")
    transcriber = WhisperTranscriber()

    with pytest.raises(AudioUnreadable, match="Could not read") as raised:
        transcriber.transcribe(audio_path)

    message = str(raised.value)
    assert str(audio_path) in message
