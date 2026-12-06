from tests.audio_probe import peak, read_samples, slice_seconds
from video_voice_replacer.cli import main
from video_voice_replacer.speak_command import print_fit_summary
from video_voice_replacer.events import EVENT_LINES_FITTED, EventBus
from video_voice_replacer.fit_clip_to_length import FitClipToLength
from video_voice_replacer.mock_speech_client import MockSpeechClient
from video_voice_replacer.speak_transcript import SpeakTranscript
from video_voice_replacer.transcript_file import write_transcript
from video_voice_replacer.transcript_segment import TranscriptSegment


def test_no_fit_timing_keeps_the_shift_warning(tmp_path, capsys):
    transcript_path, output_path = _short_slots(tmp_path)

    exit_code = main(
        [
            "speak",
            str(transcript_path),
            str(output_path),
            "--mock-voice",
            "--no-fit-timing",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Line at 0:00.0 ran long; later lines shifted by 0.2s." in captured.out
    assert "Fitted" not in captured.out


def test_fitting_prints_the_summary(tmp_path, capsys):
    transcript_path, output_path = _short_slots(tmp_path)

    exit_code = main(
        [
            "speak",
            str(transcript_path),
            str(output_path),
            "--mock-voice",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Fitted 2 lines to the original timing (2 hit the speed limit)." in captured.out
    assert "shifted by 0.2s" not in captured.out


def test_one_fitted_line_uses_the_singular(capsys):
    print_fit_summary({"fitted_count": 1, "limit_count": 0})

    captured = capsys.readouterr()
    assert captured.out == (
        "Fitted 1 line to the original timing (0 hit the speed limit).\n"
    )


def test_a_blank_line_stays_silent_while_fitting(tmp_path):
    transcript_path = tmp_path / "transcript.json"
    output_path = tmp_path / "voice.wav"
    segments = [
        TranscriptSegment(start=0.0, end=0.5, text=""),
        TranscriptSegment(start=0.5, end=0.9, text="hello"),
    ]
    write_transcript(transcript_path, segments)
    speech_client = MockSpeechClient()
    events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_LINES_FITTED, events.append)
    command = SpeakTranscript(
        transcript_path=transcript_path,
        output_path=output_path,
        event_bus=event_bus,
        speech_client=speech_client,
        confirmer=_accept,
        voice_label="eve",
        fit_clip=FitClipToLength,
    )

    command.call()

    samples, sample_rate = read_samples(output_path)
    gap = slice_seconds(samples, sample_rate, 0.1, 0.4)
    spoken = slice_seconds(samples, sample_rate, 0.55, 0.85)
    assert speech_client.texts == ["hello"]
    assert peak(gap) == 0
    assert peak(spoken) > 3000
    assert events[0]["fitted_count"] == 0
    assert events[0]["limit_count"] == 0


def _short_slots(tmp_path):
    transcript_path = tmp_path / "transcript.json"
    output_path = tmp_path / "voice.wav"
    segments = [
        TranscriptSegment(start=0.0, end=0.2, text="one"),
        TranscriptSegment(start=0.2, end=0.4, text="two"),
    ]
    write_transcript(transcript_path, segments)
    return transcript_path, output_path


def _accept(*, voice_label, character_count, estimated_dollars):
    return True
