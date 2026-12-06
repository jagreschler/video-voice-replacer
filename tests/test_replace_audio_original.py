import pytest

from tests.media_probe import measure_band_rms
from tests.sample_videos import run_ffmpeg, write_tone
from video_voice_replacer.cli import main


class _OriginalMix:
    def __init__(self, plain_level, mixed_level, plain_stdout, mixed_stdout):
        self.plain_level = plain_level
        self.mixed_level = mixed_level
        self.plain_stdout = plain_stdout
        self.mixed_stdout = mixed_stdout


@pytest.fixture
def original_mix(talking_video, tmp_path, capsys):
    voice_path = tmp_path / "new-voice.wav"
    background_path = tmp_path / "background.wav"
    original_path = tmp_path / "voice.wav"
    plain_path = tmp_path / "plain.mp4"
    mixed_path = tmp_path / "mixed.mp4"
    write_tone(
        voice_path,
        frequency=800,
        seconds=0.25,
        sample_rate=16000,
        volume=0.4,
    )
    write_tone(
        background_path,
        frequency=200,
        seconds=1,
        sample_rate=48000,
        channel_count=2,
        codec="pcm_f32le",
        volume=0.5,
    )
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=3000:sample_rate=16000",
            "-af",
            "adelay=600:all=1",
            "-t",
            "1",
            "-c:a",
            "pcm_s16le",
            str(original_path),
        ]
    )
    plain_code = main(
        [
            "replace-audio",
            str(talking_video),
            str(voice_path),
            "-o",
            str(plain_path),
            "--background",
            str(background_path),
        ]
    )
    plain_captured = capsys.readouterr()
    mixed_code = main(
        [
            "replace-audio",
            str(talking_video),
            str(voice_path),
            "-o",
            str(mixed_path),
            "--background",
            str(background_path),
            "--with-original",
            str(original_path),
        ]
    )
    mixed_captured = capsys.readouterr()
    assert plain_code == 0
    assert mixed_code == 0
    plain_level = measure_band_rms(plain_path, 3000, 1)
    mixed_level = measure_band_rms(mixed_path, 3000, 1)
    return _OriginalMix(
        plain_level=plain_level,
        mixed_level=mixed_level,
        plain_stdout=plain_captured.out,
        mixed_stdout=mixed_captured.out,
    )


def test_with_original_is_audible_where_the_new_voice_is_silent(original_mix):
    assert original_mix.mixed_level > original_mix.plain_level + 12


def test_replace_audio_says_the_original_is_mixed_in_for_sync(original_mix):
    assert original_mix.plain_stdout == ""
    assert "checking sync" in original_mix.mixed_stdout
    assert original_mix.mixed_stdout.count("\n") == 1
