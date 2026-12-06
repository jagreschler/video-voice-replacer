from tests.media_probe import measure_duration, stream_duration
from tests.sample_videos import write_tone
from video_voice_replacer.cli import main


def test_with_original_does_not_outlast_the_new_voice(talking_video, tmp_path):
    voice_path = tmp_path / "new-voice.wav"
    original_path = tmp_path / "voice.wav"
    plain_path = tmp_path / "plain.mp4"
    mixed_path = tmp_path / "mixed.mp4"
    write_tone(voice_path, frequency=800, seconds=0.3, sample_rate=16000)
    write_tone(original_path, frequency=500, seconds=1.2, sample_rate=16000)
    plain_code = _replace(talking_video, voice_path, plain_path, original_path=None)
    mixed_code = _replace(
        talking_video,
        voice_path,
        mixed_path,
        original_path=original_path,
    )
    plain_duration = stream_duration(plain_path, "a:0")
    mixed_duration = stream_duration(mixed_path, "a:0")
    original_duration = measure_duration(original_path)

    assert plain_code == 0
    assert mixed_code == 0
    assert original_duration > plain_duration + 0.5
    assert mixed_duration < plain_duration + 0.05


def test_with_original_does_not_outlast_the_background(talking_video, tmp_path):
    voice_path = tmp_path / "new-voice.wav"
    background_path = tmp_path / "background.wav"
    original_path = tmp_path / "voice.wav"
    plain_path = tmp_path / "plain.mp4"
    mixed_path = tmp_path / "mixed.mp4"
    write_tone(voice_path, frequency=800, seconds=0.3, sample_rate=16000)
    write_tone(
        background_path,
        frequency=200,
        seconds=1,
        sample_rate=48000,
        channel_count=2,
        codec="pcm_f32le",
    )
    write_tone(original_path, frequency=500, seconds=1.6, sample_rate=16000)
    plain_code = _replace(
        talking_video,
        voice_path,
        plain_path,
        background_path=background_path,
    )
    mixed_code = _replace(
        talking_video,
        voice_path,
        mixed_path,
        background_path=background_path,
        original_path=original_path,
    )
    plain_duration = stream_duration(plain_path, "a:0")
    mixed_duration = stream_duration(mixed_path, "a:0")
    original_duration = measure_duration(original_path)
    duration_gap = abs(mixed_duration - plain_duration)

    assert plain_code == 0
    assert mixed_code == 0
    assert original_duration > plain_duration + 0.4
    assert duration_gap < 0.05


def _replace(video_path, voice_path, output_path, background_path=None, original_path=None):
    arguments = [
        "replace-audio",
        str(video_path),
        str(voice_path),
        "-o",
        str(output_path),
    ]
    if background_path is not None:
        arguments.append("--background")
        arguments.append(str(background_path))
    if original_path is not None:
        arguments.append("--with-original")
        arguments.append(str(original_path))
    return main(arguments)
