import av
import pytest

from video_voice_replacer.errors import AudioUnreadable
from video_voice_replacer.transcript_segment import TranscriptSegment
from video_voice_replacer.whisper_transcriber import WhisperTranscriber


def test_transcribe_returns_one_line_per_sentence(monkeypatch, tmp_path):
    class WhisperWord:
        def __init__(self, start, end, word):
            self.start = start
            self.end = end
            self.word = word

    class WhisperSegment:
        def __init__(self, words):
            self.words = words

    seen = {}

    class FakeWhisperModel:
        def __init__(self, *args, **kwargs):
            pass

        def transcribe(self, audio_path, **kwargs):
            seen["word_timestamps"] = kwargs["word_timestamps"]
            words = [
                WhisperWord(0.0, 0.4, " We've"),
                WhisperWord(0.5, 1.1, " got."),
                WhisperWord(1.4, 1.8, " No"),
                WhisperWord(1.9, 2.3, " way."),
            ]
            segment = WhisperSegment(words)
            info = object()
            return [segment], info

    monkeypatch.setattr(
        "video_voice_replacer.whisper_transcriber.WhisperModel",
        FakeWhisperModel,
    )
    audio_path = tmp_path / "speech.wav"
    audio_path.write_bytes(b"RIFF")
    transcriber = WhisperTranscriber()

    segments = transcriber.transcribe(audio_path)

    assert seen["word_timestamps"] is True
    assert len(segments) == 2
    first = segments[0]
    assert isinstance(first, TranscriptSegment)
    assert first.start == 0.0
    assert first.end == 1.1
    assert first.text == "We've got."
    second = segments[1]
    assert isinstance(second, TranscriptSegment)
    assert second.start == 1.4
    assert second.end == 2.3
    assert second.text == "No way."


def test_transcribe_returns_no_lines_when_whisper_has_no_words(monkeypatch, tmp_path):
    class WhisperSegment:
        def __init__(self):
            self.words = None

    class FakeWhisperModel:
        def __init__(self, *args, **kwargs):
            pass

        def transcribe(self, audio_path, **kwargs):
            info = object()
            return [WhisperSegment()], info

    monkeypatch.setattr(
        "video_voice_replacer.whisper_transcriber.WhisperModel",
        FakeWhisperModel,
    )
    audio_path = tmp_path / "speech.wav"
    audio_path.write_bytes(b"RIFF")
    transcriber = WhisperTranscriber()

    segments = transcriber.transcribe(audio_path)

    assert segments == []


def test_transcribe_reports_audio_the_model_cannot_decode(monkeypatch, tmp_path):
    class FakeWhisperModel:
        def __init__(self, *args, **kwargs):
            pass

        def transcribe(self, audio_path, **kwargs):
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
