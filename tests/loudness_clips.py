from tests.sample_videos import run_ffmpeg, write_tone
from video_voice_replacer.cli import main
from video_voice_replacer.measure_integrated_loudness import (
    MeasureIntegratedLoudness,
)


def tone_and_video(directory, reference_volume, voice_volume):
    reference_path = directory / "reference.wav"
    voice_path = directory / "voice.wav"
    video_path = directory / "in.mp4"
    output_path = directory / "out.mp4"
    write_level_tone(reference_path, reference_volume)
    write_level_tone(voice_path, voice_volume)
    write_video_with_tone(video_path, reference_path)
    return video_path, voice_path, output_path


def replace_audio(video_path, voice_path, output_path):
    return main(
        [
            "replace-audio",
            str(video_path),
            str(voice_path),
            "-o",
            str(output_path),
        ]
    )


def write_level_tone(path, volume):
    write_tone(
        path,
        frequency=440,
        seconds=2,
        sample_rate=48000,
        volume=volume,
    )


def write_video_with_tone(path, audio_path):
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=160x120:rate=10",
            "-i",
            str(audio_path),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            str(path),
        ]
    )


def write_silent_video(path):
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=160x120:rate=10",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=48000:cl=mono",
            "-t",
            "2",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            str(path),
        ]
    )


def integrated_loudness(path):
    command = MeasureIntegratedLoudness(audio_path=path)
    return command.call()
