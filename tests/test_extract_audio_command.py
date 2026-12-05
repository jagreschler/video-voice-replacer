from video_voice_replacer.cli import main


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
