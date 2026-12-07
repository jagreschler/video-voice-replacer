from tests.media_probe import count_streams, measure_duration, stream_duration
from tests.sample_videos import write_tone
from video_voice_replacer.cli import main


def test_replace_audio_writes_the_video(talking_video, speech_audio, tmp_path):
    output_path = tmp_path / "from-cli.mp4"

    exit_code = main(
        [
            "replace-audio",
            str(talking_video),
            str(speech_audio),
            "-o",
            str(output_path),
        ]
    )

    assert exit_code == 0
    assert output_path.is_file()
    assert count_streams(output_path, "v") == 1
    assert count_streams(output_path, "a") == 1


def test_replace_audio_mixes_a_background(talking_video, tmp_path):
    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "background.wav"
    output_path = tmp_path / "from-cli.mp4"
    write_tone(voice_path, frequency=2000, seconds=0.3, sample_rate=16000)
    write_tone(
        background_path,
        frequency=200,
        seconds=1,
        sample_rate=48000,
        channel_count=2,
        codec="pcm_f32le",
    )
    video_duration = stream_duration(talking_video, "v:0")
    voice_duration = measure_duration(voice_path)

    exit_code = main(
        [
            "replace-audio",
            str(talking_video),
            str(voice_path),
            "-o",
            str(output_path),
            "--background",
            str(background_path),
        ]
    )

    audio_duration = stream_duration(output_path, "a:0")
    duration_gap = abs(audio_duration - video_duration)
    assert exit_code == 0
    assert voice_duration < video_duration / 2
    assert count_streams(output_path, "v") == 1
    assert count_streams(output_path, "a") == 1
    assert duration_gap < 0.05
