import pytest

from tests.sample_videos import run_ffmpeg


@pytest.fixture(autouse=True)
def whisper_stays_offline(monkeypatch):
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")


@pytest.fixture
def talking_video(tmp_path):
    video_path = tmp_path / "talking.mp4"
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=160x120:rate=10",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:sample_rate=16000",
            "-t",
            "1",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            str(video_path),
        ]
    )
    return video_path


@pytest.fixture
def speech_audio(tmp_path):
    audio_path = tmp_path / "speech.wav"
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:sample_rate=16000",
            "-t",
            "0.3",
            "-c:a",
            "pcm_s16le",
            str(audio_path),
        ]
    )
    return audio_path


@pytest.fixture
def silent_video(tmp_path):
    video_path = tmp_path / "silent.mp4"
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=160x120:rate=10",
            "-t",
            "1",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(video_path),
        ]
    )
    return video_path
