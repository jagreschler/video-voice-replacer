import subprocess

from tests.sample_videos import write_tone
from video_voice_replacer.cli import main


def test_replace_audio_rejects_a_missing_original_before_ffmpeg(
    talking_video, speech_audio, tmp_path, monkeypatch, capsys
):
    original_path = tmp_path / "voice.wav"
    output_path = tmp_path / "out.mp4"
    _forbid_programs(monkeypatch)

    exit_code = main(
        [
            "replace-audio",
            str(talking_video),
            str(speech_audio),
            "-o",
            str(output_path),
            "--background",
            str(speech_audio),
            "--with-original",
            str(original_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "does not exist" in captured.err
    assert "original" in captured.err
    assert not output_path.exists()


def test_replace_audio_rejects_an_unreadable_original_before_ffmpeg(
    talking_video, speech_audio, tmp_path, monkeypatch, capsys
):
    original_path = tmp_path / "voice.wav"
    original_path.write_bytes(b"secret")
    original_path.chmod(0)
    output_path = tmp_path / "out.mp4"
    _forbid_programs(monkeypatch)

    exit_code = main(
        [
            "replace-audio",
            str(talking_video),
            str(speech_audio),
            "-o",
            str(output_path),
            "--with-original",
            str(original_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Could not read" in captured.err
    assert not output_path.exists()


def test_replace_audio_refuses_to_overwrite_the_original_voice(
    talking_video, speech_audio, tmp_path, monkeypatch, capsys
):
    original_path = tmp_path / "voice.wav"
    write_tone(original_path, frequency=500, seconds=0.3)
    original_bytes = original_path.read_bytes()
    _forbid_programs(monkeypatch)

    exit_code = main(
        [
            "replace-audio",
            str(talking_video),
            str(speech_audio),
            "-o",
            str(original_path),
            "--with-original",
            str(original_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "same as the original" in captured.err
    assert original_path.read_bytes() == original_bytes


def _forbid_programs(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("ffmpeg ran")

    monkeypatch.setattr(subprocess, "run", refuse)
