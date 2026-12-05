from video_voice_replacer.cli import main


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
