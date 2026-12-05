import array
import json
import subprocess
import sys
import wave

from video_voice_replacer.cli import main
from video_voice_replacer.mock_speech_client import MockSpeechClient
from video_voice_replacer.cost_prompt import confirm_speech_cost
from video_voice_replacer.errors import AudioUnreadable
from video_voice_replacer.transcript_segment import TranscriptSegment


def test_extract_audio_writes_the_wav(talking_video, tmp_path):
    output_path = tmp_path / "from-cli.wav"

    exit_code = main(
        [
            "extract-audio",
            str(talking_video),
            str(output_path),
        ]
    )

    assert exit_code == 0
    assert output_path.is_file()


def test_extract_audio_reports_a_video_with_no_audio(silent_video, tmp_path, capsys):
    output_path = tmp_path / "silent.wav"

    exit_code = main(
        [
            "extract-audio",
            str(silent_video),
            str(output_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "no audio" in captured.err
    assert not output_path.exists()


def test_transcribe_writes_the_transcript(speech_audio, tmp_path, monkeypatch):
    segment = TranscriptSegment(start=0.2, end=0.8, text="hello there")

    class FakeTranscriber:
        def transcribe(self, audio_path):
            return [segment]

    monkeypatch.setattr(
        "video_voice_replacer.transcribe_command.WhisperTranscriber",
        FakeTranscriber,
    )
    output_path = tmp_path / "transcript.json"

    exit_code = main(
        [
            "transcribe",
            str(speech_audio),
            str(output_path),
        ]
    )

    transcript_text = output_path.read_text(encoding="utf-8")
    records = json.loads(transcript_text)
    assert exit_code == 0
    assert len(records) == 1
    record = records[0]
    assert record["start"] == segment.start
    assert record["end"] == segment.end
    assert record["text"] == segment.text


def test_transcribe_reports_a_missing_audio_file(tmp_path, capsys):
    audio_path = tmp_path / "missing.wav"
    output_path = tmp_path / "transcript.json"

    exit_code = main(
        [
            "transcribe",
            str(audio_path),
            str(output_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "does not exist" in captured.err
    assert not output_path.exists()


def test_transcribe_reports_an_unreadable_audio_file(speech_audio, tmp_path, capsys):
    speech_audio.chmod(0)
    output_path = tmp_path / "transcript.json"

    exit_code = main(
        [
            "transcribe",
            str(speech_audio),
            str(output_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Could not read" in captured.err
    assert not output_path.exists()


def test_transcribe_reports_audio_that_is_not_audio(speech_audio, tmp_path, capsys, monkeypatch):
    class UndecodableTranscriber:
        def transcribe(self, audio_path):
            raise AudioUnreadable(
                f"Could not read this audio file: {audio_path}"
            )

    monkeypatch.setattr(
        "video_voice_replacer.transcribe_command.WhisperTranscriber",
        UndecodableTranscriber,
    )
    output_path = tmp_path / "transcript.json"

    exit_code = main(
        [
            "transcribe",
            str(speech_audio),
            str(output_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Could not read" in captured.err
    assert "Could not transcribe" not in captured.err
    assert not output_path.exists()


def test_transcribe_reports_a_transcription_failure(speech_audio, tmp_path, capsys, monkeypatch):
    class FailingTranscriber:
        def transcribe(self, audio_path):
            raise RuntimeError("out of memory")

    monkeypatch.setattr(
        "video_voice_replacer.transcribe_command.WhisperTranscriber",
        FailingTranscriber,
    )
    output_path = tmp_path / "transcript.json"

    exit_code = main(
        [
            "transcribe",
            str(speech_audio),
            str(output_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert f"Could not transcribe {speech_audio}: out of memory" in captured.err
    assert "Could not read" not in captured.err
    assert not output_path.exists()


def test_edit_reports_a_missing_transcript(tmp_path, capsys):
    transcript_path = tmp_path / "missing.json"

    exit_code = main(
        [
            "edit",
            str(transcript_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "does not exist" in captured.err


def test_edit_reports_an_invalid_transcript(tmp_path, capsys):
    transcript_path = tmp_path / "notes.json"
    transcript_path.write_text("nope", encoding="utf-8")

    exit_code = main(
        [
            "edit",
            str(transcript_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Could not read" in captured.err


def test_extract_and_transcribe_do_not_import_tkinter(tmp_path):
    video_path = tmp_path / "missing.mp4"
    audio_path = tmp_path / "missing.wav"
    output_path = tmp_path / "out"
    script = """
import sys
from video_voice_replacer.cli import main
main(["extract-audio", sys.argv[1], sys.argv[3]])
main(["transcribe", sys.argv[2], sys.argv[3]])
if "tkinter" in sys.modules:
    raise SystemExit("tkinter was imported")
"""

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            script,
            str(video_path),
            str(audio_path),
            str(output_path),
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr


def test_speak_missing_key_exits_without_a_prompt(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    prompted = []

    def confirmer(*, character_count, estimated_dollars):
        prompted.append(character_count)
        return True

    monkeypatch.setattr(
        "video_voice_replacer.speak_command.confirm_speech_cost",
        confirmer,
    )
    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text(
        '[{"start": 0.0, "end": 1.0, "text": "hello"}]\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "voice.wav"

    exit_code = main(["speak", str(transcript_path), str(output_path)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert prompted == []
    assert "Continue?" not in captured.out
    assert "Continue?" not in captured.err
    assert "XAI_API_KEY" in captured.err
    assert not output_path.exists()


def test_speak_blank_key_exits_without_a_prompt(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "   ")
    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text(
        '[{"start": 0.0, "end": 1.0, "text": "hello"}]\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "voice.wav"

    exit_code = main(["speak", str(transcript_path), str(output_path)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Continue?" not in captured.out
    assert "XAI_API_KEY" in captured.err
    assert not output_path.exists()


def test_speak_cancel_exits_zero(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    monkeypatch.setattr("builtins.input", lambda: "no")
    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text(
        '[{"start": 0.0, "end": 1.0, "text": "hello"}]\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "voice.wav"

    exit_code = main(
        ["speak", str(transcript_path), str(output_path)],
        build_speech_client=_MockVoiceFactory(),
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "5 characters" in captured.out
    assert "Estimated cost: $0.000075" in captured.out
    assert "Continue? [y/N]" in captured.out
    assert "Cancelled." in captured.out
    assert not output_path.exists()


def test_speak_yes_skips_the_question(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")

    def explode():
        raise AssertionError("prompted")

    monkeypatch.setattr("builtins.input", explode)
    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text(
        '[{"start": 0.0, "end": 1.0, "text": "hello"}]\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "voice.wav"

    exit_code = main(
        ["speak", str(transcript_path), str(output_path), "--yes"],
        build_speech_client=_MockVoiceFactory(),
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert output_path.is_file()
    assert "Continue?" not in captured.out
    assert "Cancelled." not in captured.out
    assert "5 characters" in captured.out
    assert "Estimated cost: $0.000075" in captured.out


def test_confirm_speech_cost_accepts_only_yes(monkeypatch, capsys):
    answers = iter(["y", "yes", "YES", "no", "", "maybe"])
    monkeypatch.setattr("builtins.input", lambda: next(answers))

    assert confirm_speech_cost(character_count=8, estimated_dollars=0.00012) is True
    assert confirm_speech_cost(character_count=8, estimated_dollars=0.00012) is True
    assert confirm_speech_cost(character_count=8, estimated_dollars=0.00012) is True
    assert confirm_speech_cost(character_count=8, estimated_dollars=0.00012) is False
    assert confirm_speech_cost(character_count=8, estimated_dollars=0.00012) is False
    assert confirm_speech_cost(character_count=8, estimated_dollars=0.00012) is False

    captured = capsys.readouterr()
    assert "8 characters" in captured.out
    assert "Estimated cost: $0.000120" in captured.out
    assert "Continue? [y/N]" in captured.out


def test_mock_voice_speaks_without_a_key_or_a_prompt(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text(
        '[{"start": 0.0, "end": 1.0, "text": "hello"}]\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "voice.wav"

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
    assert output_path.is_file()
    assert "Continue?" not in captured.out
    assert "dry run" in captured.out.lower()
    assert _count_marker(output_path, 1000) > 0


class _MockVoiceFactory:
    def __init__(self, *, duration_seconds=0.01):
        self.duration_seconds = duration_seconds

    def call(self):
        return MockSpeechClient(duration_seconds=self.duration_seconds)


def _count_marker(path, marker):
    wav_file = wave.open(str(path), "rb")
    try:
        frames = wav_file.readframes(wav_file.getnframes())
    finally:
        wav_file.close()
    samples = array.array("h")
    samples.frombytes(frames)
    count = 0
    for sample in samples:
        if sample == marker:
            count = count + 1
    return count
