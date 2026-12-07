from tests.audio_probe import peak, read_samples, rising_crossings, slice_seconds
from tests.media_probe import measure_duration
from tests.speak_fakes import eve_catalog
from video_voice_replacer.cli import main
from video_voice_replacer.mock_speech_client import MockSpeechClient
from video_voice_replacer.transcript_file import write_transcript
from video_voice_replacer.transcript_segment import TranscriptSegment


def test_a_long_clip_keeps_every_frame_and_warns(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path = tmp_path / "transcript.json"
    output_path = tmp_path / "voice.wav"
    segments = [
        TranscriptSegment(start=5.1, end=5.5, text="first"),
        TranscriptSegment(start=5.9, end=6.4, text="second"),
    ]
    write_transcript(transcript_path, segments)

    class LongClipFactory:
        def call(self):
            return MockSpeechClient(duration_seconds=1.6)

    exit_code = main(
        ["speak", str(transcript_path), str(output_path), "--yes", "--no-fit-timing"],
        build_speech_client=LongClipFactory(),
        voice_catalog=eve_catalog(),
    )

    captured = capsys.readouterr()
    duration = measure_duration(output_path)
    samples, sample_rate = read_samples(output_path)
    early = slice_seconds(samples, sample_rate, 5.2, 5.6)
    still_first = slice_seconds(samples, sample_rate, 6.1, 6.5)
    second = slice_seconds(samples, sample_rate, 6.9, 7.3)
    before = slice_seconds(samples, sample_rate, 4.0, 5.0)
    early_crossings = rising_crossings(early)
    still_crossings = rising_crossings(still_first)
    second_crossings = rising_crossings(second)
    pitch_ratio = max(early_crossings, second_crossings) / min(early_crossings, second_crossings)
    assert exit_code == 0
    assert peak(before) == 0
    assert peak(early) > 3000
    assert peak(still_first) > 3000
    assert peak(second) > 3000
    assert abs(early_crossings - still_crossings) < early_crossings * 0.25
    assert pitch_ratio > 1.2
    assert duration >= 1.6 + 1.6
    assert "Line at 0:05.1 ran long; later lines shifted by 0.8s." in captured.out


def test_a_tiny_overrun_prints_nothing_and_a_long_one_prints(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path = tmp_path / "transcript.json"
    output_path = tmp_path / "voice.wav"
    segments = [
        TranscriptSegment(start=0.0, end=0.3, text="one"),
        TranscriptSegment(start=0.36, end=0.5, text="two"),
        TranscriptSegment(start=0.8, end=1.2, text="three"),
    ]
    write_transcript(transcript_path, segments)

    class TwoLengthFactory:
        def call(self):
            return _TwoLengthClient()

    exit_code = main(
        ["speak", str(transcript_path), str(output_path), "--yes", "--no-fit-timing"],
        build_speech_client=TwoLengthFactory(),
        voice_catalog=eve_catalog(),
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Line at 0:00.0 ran long" not in captured.out
    assert "0.0s" not in captured.out
    assert "Line at 0:00.4 ran long; later lines shifted by 1.2s." in captured.out


class _TwoLengthClient:
    def __init__(self):
        self.texts = []

    def synthesize(self, text):
        self.texts.append(text)
        count = len(self.texts)
        duration = 0.2
        if count == 1:
            duration = 0.4
        if count == 2:
            duration = 1.6
        client = MockSpeechClient(duration_seconds=duration)
        wav_bytes = client.synthesize(text)
        return wav_bytes
