import array
import wave

from video_voice_replacer.cli import main
from video_voice_replacer.mock_speech_client import MockSpeechClient
from video_voice_replacer.cost_prompt import confirm_speech_cost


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
