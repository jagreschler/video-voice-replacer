from video_voice_replacer.transcript_segment import TranscriptSegment
from video_voice_replacer.whisper_transcriber import WhisperTranscriber


def test_transcribe_maps_whisper_segments(monkeypatch, tmp_path):
    class WhisperSegment:
        def __init__(self, start, end, text):
            self.start = start
            self.end = end
            self.text = text

    seen = {}

    class FakeWhisperModel:
        def __init__(self, model_name, device, compute_type):
            seen["model_name"] = model_name
            seen["device"] = device
            seen["compute_type"] = compute_type

        def transcribe(self, audio_path):
            seen["audio_path"] = audio_path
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

    assert seen["model_name"] == "base"
    assert seen["device"] == "cpu"
    assert seen["compute_type"] == "int8"
    assert seen["audio_path"] == str(audio_path)
    assert len(segments) == 2
    first = segments[0]
    assert isinstance(first, TranscriptSegment)
    assert first.start == 1.25
    assert first.end == 2.5
    assert first.text == "second word"
    second = segments[1]
    assert second.start == 0.0
    assert second.text == "first"
