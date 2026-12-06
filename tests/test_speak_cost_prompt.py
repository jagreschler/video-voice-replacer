from tests.mock_voice_factory import MockVoiceFactory
from tests.speak_fakes import eve_catalog
from video_voice_replacer.cli import main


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
        voice_catalog=eve_catalog(),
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
        voice_catalog=eve_catalog(),
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert output_path.is_file()
    assert "Continue?" not in captured.out
    assert "Cancelled." not in captured.out
    assert "5 characters" in captured.out
    assert "Estimated cost: $0.000075" in captured.out
