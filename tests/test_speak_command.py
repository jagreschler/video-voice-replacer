from tests.audio_probe import peak, read_samples
from tests.mock_voice_factory import MockVoiceFactory
from video_voice_replacer.cli import main
from video_voice_replacer.fixed_voice_catalog import FixedVoiceCatalog
from video_voice_replacer.listed_voice import ListedVoice


def test_speak_missing_key_exits_without_a_prompt(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    prompted = []

    def confirmer(*, voice_id, character_count, estimated_dollars):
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
        build_speech_client=MockVoiceFactory(),
        voice_catalog=_eve_catalog(),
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
        build_speech_client=MockVoiceFactory(),
        voice_catalog=_eve_catalog(),
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert output_path.is_file()
    assert "Continue?" not in captured.out
    assert "Cancelled." not in captured.out
    assert "5 characters" in captured.out
    assert "Estimated cost: $0.000075" in captured.out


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
    samples = read_samples(output_path)[0]
    assert peak(samples) > 3000


def test_every_blank_line_exits_before_the_cost_question(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    listed = []

    class ExplodingCatalog:
        def list_voices(self):
            listed.append("listed")
            raise AssertionError("listed voices")

    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text(
        '[{"start": 0.0, "end": 1.0, "text": ""},'
        '{"start": 1.0, "end": 2.0, "text": "  "}]\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "voice.wav"

    exit_code = main(
        ["speak", str(transcript_path), str(output_path)],
        build_speech_client=MockVoiceFactory(),
        voice_catalog=ExplodingCatalog(),
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert listed == []
    assert captured.err == "Every line is blank, so there is nothing to speak.\n"
    assert "Continue?" not in captured.out
    assert "Continue?" not in captured.err
    assert "characters" not in captured.out
    assert "Estimated cost" not in captured.out
    assert not output_path.exists()


def _eve_catalog():
    voice = ListedVoice(voice_id="eve", name="Eve")
    catalog = FixedVoiceCatalog(voices=[voice])
    return catalog
