import pytest

from tests.audio_probe import peak, read_samples, slice_seconds
from tests.media_probe import measure_duration
from tests.mock_voice_factory import MockVoiceFactory
from tests.speak_fakes import voice_catalog
from video_voice_replacer.cli import main
from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.events import EventBus
from video_voice_replacer.mock_speech_client import MockSpeechClient
from video_voice_replacer.speak_transcript import SpeakTranscript
from video_voice_replacer.transcript_file import write_transcript
from video_voice_replacer.transcript_segment import TranscriptSegment


def test_blank_lines_stay_silent_and_are_left_out_of_the_cost(tmp_path):
    transcript_path = tmp_path / "transcript.json"
    output_path = tmp_path / "voice.wav"
    segments = [
        TranscriptSegment(start=0.0, end=1.0, text=""),
        TranscriptSegment(start=1.0, end=1.5, text="   "),
        TranscriptSegment(start=1.5, end=2.2, text=" hello"),
        TranscriptSegment(start=2.2, end=3.5, text="\n"),
    ]
    write_transcript(transcript_path, segments)
    speech_client = MockSpeechClient()
    seen = {}

    def accept(*, voice_label, character_count, estimated_dollars):
        seen["character_count"] = character_count
        return True

    command = SpeakTranscript(
        transcript_path=transcript_path,
        output_path=output_path,
        event_bus=EventBus(),
        speech_client=speech_client,
        confirmer=accept,
        voice_label="eve",
    )

    command.call()

    duration = measure_duration(output_path)
    samples, sample_rate = read_samples(output_path)
    leading_gap = slice_seconds(samples, sample_rate, 0.2, 0.8)
    spoken = slice_seconds(samples, sample_rate, 1.6, 1.9)
    trailing_gap = slice_seconds(samples, sample_rate, 2.6, 3.2)
    assert speech_client.texts == [" hello"]
    assert seen["character_count"] == len(" hello")
    assert duration >= 3.5
    assert peak(leading_gap) == 0
    assert peak(spoken) > 3000
    assert peak(trailing_gap) == 0


def test_an_all_blank_transcript_is_not_priced_or_spoken(tmp_path):
    transcript_path = tmp_path / "transcript.json"
    output_path = tmp_path / "voice.wav"
    segments = [
        TranscriptSegment(start=0.0, end=1.0, text=""),
        TranscriptSegment(start=1.0, end=2.0, text=" \t"),
    ]
    write_transcript(transcript_path, segments)
    speech_client = MockSpeechClient()
    asked = []

    def confirmer(*, voice_label, character_count, estimated_dollars):
        asked.append(character_count)
        return True

    command = SpeakTranscript(
        transcript_path=transcript_path,
        output_path=output_path,
        event_bus=EventBus(),
        speech_client=speech_client,
        confirmer=confirmer,
        voice_label="eve",
    )

    with pytest.raises(SpeechFailed, match="nothing to speak"):
        command.call()

    assert asked == []
    assert speech_client.texts == []
    assert not output_path.exists()


def test_every_blank_line_exits_before_the_cost_question(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path, output_path = _blank_transcript(tmp_path)

    exit_code = main(
        ["speak", str(transcript_path), str(output_path)],
        build_speech_client=MockVoiceFactory(),
        voice_catalog=voice_catalog("eve"),
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.err == "Every line is blank, so there is nothing to speak.\n"
    assert "Continue?" not in captured.out
    assert "Continue?" not in captured.err
    assert "characters" not in captured.out
    assert "Estimated cost" not in captured.out
    assert not output_path.exists()


def test_an_unknown_voice_on_a_blank_transcript_is_reported_first(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path, output_path = _blank_transcript(tmp_path)

    exit_code = main(
        ["speak", str(transcript_path), str(output_path), "--voice", "nope"],
        build_speech_client=MockVoiceFactory(),
        voice_catalog=voice_catalog("eve"),
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.err == (
        "Unknown voice: nope. "
        "Run video-voice-replacer voices to see the choices.\n"
    )
    assert "nothing to speak" not in captured.err
    assert "Continue?" not in captured.out
    assert "Estimated cost" not in captured.out
    assert not output_path.exists()


def _blank_transcript(tmp_path):
    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text(
        '[{"start": 0.0, "end": 1.0, "text": ""},'
        '{"start": 1.0, "end": 2.0, "text": "  "}]\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "voice.wav"
    return transcript_path, output_path
