from tests.sample_videos import write_tone
from video_voice_replacer.cli import main


def test_replace_audio_refuses_to_overwrite_the_input(talking_video, speech_audio, capsys):
    original_bytes = talking_video.read_bytes()

    exit_code = main(
        [
            "replace-audio",
            str(talking_video),
            str(speech_audio),
            "-o",
            str(talking_video),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "same as the input" in captured.err
    assert talking_video.read_bytes() == original_bytes


def test_replace_audio_reports_a_missing_voice(talking_video, tmp_path, capsys):
    voice_path = tmp_path / "missing.wav"
    output_path = tmp_path / "out.mp4"
    original_bytes = talking_video.read_bytes()

    exit_code = main(
        [
            "replace-audio",
            str(talking_video),
            str(voice_path),
            "-o",
            str(output_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "does not exist" in captured.err
    assert not output_path.exists()
    assert talking_video.read_bytes() == original_bytes


def test_replace_audio_reports_a_missing_video(speech_audio, tmp_path, capsys):
    video_path = tmp_path / "missing.mp4"
    output_path = tmp_path / "out.mp4"

    exit_code = main(
        [
            "replace-audio",
            str(video_path),
            str(speech_audio),
            "-o",
            str(output_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "does not exist" in captured.err
    assert not output_path.exists()


def test_replace_audio_reports_an_unreadable_video(speech_audio, tmp_path, capsys):
    video_path = tmp_path / "notes.mp4"
    video_path.write_text("not a video")
    output_path = tmp_path / "out.mp4"

    exit_code = main(
        [
            "replace-audio",
            str(video_path),
            str(speech_audio),
            "-o",
            str(output_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Could not replace" in captured.err
    assert not output_path.exists()


def test_replace_audio_reports_missing_ffmpeg(
    talking_video, speech_audio, tmp_path, monkeypatch, capsys
):
    output_path = tmp_path / "out.mp4"
    empty_directory = tmp_path / "empty-bin"
    empty_directory.mkdir()
    monkeypatch.setenv("PATH", str(empty_directory))

    exit_code = main(
        [
            "replace-audio",
            str(talking_video),
            str(speech_audio),
            "-o",
            str(output_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "ffmpeg" in captured.err
    assert not output_path.exists()


def test_replace_audio_reports_a_missing_background(talking_video, speech_audio, tmp_path, capsys):
    background_path = tmp_path / "missing-background.wav"
    output_path = tmp_path / "out.mp4"
    original_bytes = talking_video.read_bytes()

    exit_code = main(
        [
            "replace-audio",
            str(talking_video),
            str(speech_audio),
            "-o",
            str(output_path),
            "--background",
            str(background_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "does not exist" in captured.err
    assert not output_path.exists()
    assert talking_video.read_bytes() == original_bytes


def test_replace_audio_refuses_to_overwrite_the_background(
    talking_video, speech_audio, tmp_path, capsys
):
    background_path = tmp_path / "background.wav"
    write_tone(background_path, frequency=200, seconds=1)
    original_bytes = background_path.read_bytes()

    exit_code = main(
        [
            "replace-audio",
            str(talking_video),
            str(speech_audio),
            "-o",
            str(background_path),
            "--background",
            str(background_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "same as the background" in captured.err
    assert background_path.read_bytes() == original_bytes
