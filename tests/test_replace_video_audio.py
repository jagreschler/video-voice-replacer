import os
import subprocess
from pathlib import Path

import pytest

from tests.media_probe import (
    count_streams,
    measure_duration,
    stream_codec_name,
    stream_duration,
)
from tests.sample_videos import run_ffmpeg
from video_voice_replacer.errors import (
    AudioReplaceFailed,
    AudioUnreadable,
    MissingFfmpeg,
    OutputMatchesInput,
    VideoUnreadable,
)
from video_voice_replacer.events import EVENT_VIDEO_AUDIO_REPLACED, EventBus
from video_voice_replacer.replace_video_audio import ReplaceVideoAudio


class _Replacement:
    def __init__(self, video_path, voice_path, output_path, original_bytes, events):
        self.video_path = video_path
        self.voice_path = voice_path
        self.output_path = output_path
        self.original_bytes = original_bytes
        self.events = events


@pytest.fixture
def replacement(talking_video, tmp_path):
    voice_path = tmp_path / "voice.wav"
    _write_tone(voice_path, frequency=880, seconds=0.3)
    output_path = tmp_path / "replaced.mp4"
    original_bytes = talking_video.read_bytes()
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VIDEO_AUDIO_REPLACED, received_events.append)
    command = ReplaceVideoAudio(
        video_path=talking_video,
        audio_path=voice_path,
        output_path=output_path,
        event_bus=event_bus,
    )
    command.call()
    return _Replacement(
        video_path=talking_video,
        voice_path=voice_path,
        output_path=output_path,
        original_bytes=original_bytes,
        events=received_events,
    )


def test_call_copies_the_picture_unchanged(replacement):
    output_path = replacement.output_path
    video_path = replacement.video_path
    output_codec = stream_codec_name(output_path, "v:0")
    input_codec = stream_codec_name(video_path, "v:0")

    assert output_path.is_file()
    assert count_streams(output_path, "v") == 1
    assert output_codec == input_codec
    assert _video_stream_md5(output_path) == _video_stream_md5(video_path)


def test_call_keeps_the_full_video_when_the_voice_is_shorter(replacement):
    input_duration = stream_duration(replacement.video_path, "v:0")
    voice_duration = measure_duration(replacement.voice_path)
    output_duration = stream_duration(replacement.output_path, "v:0")
    duration_gap = abs(output_duration - input_duration)

    assert voice_duration < input_duration / 2
    assert duration_gap < 0.05


def test_call_uses_the_new_aac_voice(replacement):
    output_path = replacement.output_path
    voice_band = _mean_volume_near(output_path, 880)
    original_band = _mean_volume_near(output_path, 440)

    assert count_streams(output_path, "a") == 1
    assert stream_codec_name(output_path, "a:0") == "aac"
    assert voice_band > original_band


def test_call_leaves_the_input_video_unchanged(replacement):
    video_bytes = replacement.video_path.read_bytes()

    assert video_bytes == replacement.original_bytes


def test_call_publishes_video_audio_replaced(replacement):
    assert len(replacement.events) == 1
    event_details = replacement.events[0]
    assert event_details["video_path"] == str(replacement.video_path)
    assert event_details["audio_path"] == str(replacement.voice_path)
    assert event_details["output_path"] == str(replacement.output_path)


def test_call_refuses_to_overwrite_the_input_video(talking_video, tmp_path, monkeypatch):
    voice_path = tmp_path / "voice.wav"
    _write_tone(voice_path, frequency=880, seconds=0.3)
    original_bytes = talking_video.read_bytes()
    link_path = tmp_path / "alias.mp4"
    link_path.symlink_to(talking_video)
    hard_link_path = tmp_path / "hard.mp4"
    os.link(talking_video, hard_link_path)
    monkeypatch.chdir(tmp_path)
    video_path = Path(talking_video.name)
    output_paths = [
        video_path,
        talking_video.resolve(),
        link_path,
        hard_link_path,
    ]

    for output_path in output_paths:
        received_events = []
        event_bus = EventBus()
        event_bus.subscribe(EVENT_VIDEO_AUDIO_REPLACED, received_events.append)
        command = ReplaceVideoAudio(
            video_path=video_path,
            audio_path=voice_path,
            output_path=output_path,
            event_bus=event_bus,
        )
        with pytest.raises(OutputMatchesInput, match="same as the input"):
            command.call()
        assert received_events == []

    assert talking_video.read_bytes() == original_bytes
    assert hard_link_path.read_bytes() == original_bytes


def test_call_raises_when_the_video_is_missing(tmp_path):
    video_path = tmp_path / "missing.mp4"
    voice_path = tmp_path / "voice.wav"
    _write_tone(voice_path, frequency=880, seconds=0.3)
    output_path = tmp_path / "replaced.mp4"
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VIDEO_AUDIO_REPLACED, received_events.append)
    command = ReplaceVideoAudio(
        video_path=video_path,
        audio_path=voice_path,
        output_path=output_path,
        event_bus=event_bus,
    )

    with pytest.raises(VideoUnreadable, match="does not exist"):
        command.call()

    assert not output_path.exists()
    assert received_events == []


def test_call_raises_when_the_voice_is_missing(talking_video, tmp_path):
    voice_path = tmp_path / "missing.wav"
    output_path = tmp_path / "replaced.mp4"
    original_bytes = talking_video.read_bytes()
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VIDEO_AUDIO_REPLACED, received_events.append)
    command = ReplaceVideoAudio(
        video_path=talking_video,
        audio_path=voice_path,
        output_path=output_path,
        event_bus=event_bus,
    )

    with pytest.raises(AudioUnreadable, match="does not exist"):
        command.call()

    assert not output_path.exists()
    assert talking_video.read_bytes() == original_bytes
    assert received_events == []


def test_call_raises_when_ffmpeg_cannot_read_the_video(tmp_path):
    video_path = tmp_path / "notes.mp4"
    video_path.write_text("not a video")
    voice_path = tmp_path / "voice.wav"
    _write_tone(voice_path, frequency=880, seconds=0.3)
    output_path = tmp_path / "replaced.mp4"
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VIDEO_AUDIO_REPLACED, received_events.append)
    command = ReplaceVideoAudio(
        video_path=video_path,
        audio_path=voice_path,
        output_path=output_path,
        event_bus=event_bus,
    )

    with pytest.raises(AudioReplaceFailed, match="Could not replace"):
        command.call()

    assert not output_path.exists()
    assert received_events == []


def test_call_raises_when_ffmpeg_is_missing(talking_video, tmp_path, monkeypatch):
    voice_path = tmp_path / "voice.wav"
    _write_tone(voice_path, frequency=880, seconds=0.3)
    output_path = tmp_path / "replaced.mp4"
    empty_directory = tmp_path / "empty-bin"
    empty_directory.mkdir()
    monkeypatch.setenv("PATH", str(empty_directory))
    command = ReplaceVideoAudio(
        video_path=talking_video,
        audio_path=voice_path,
        output_path=output_path,
        event_bus=EventBus(),
    )

    with pytest.raises(MissingFfmpeg, match="ffmpeg"):
        command.call()

    assert not output_path.exists()


def _write_tone(path, frequency, seconds):
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency={frequency}:sample_rate=16000",
            "-t",
            str(seconds),
            "-c:a",
            "pcm_s16le",
            str(path),
        ]
    )


def _video_stream_md5(path):
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-c",
        "copy",
        "-f",
        "md5",
        "-",
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=True)
    return completed.stdout.strip()


def _mean_volume_near(path, frequency):
    low_frequency = frequency - 30
    high_frequency = frequency + 30
    audio_filter = (
        f"highpass=f={low_frequency},lowpass=f={high_frequency},volumedetect"
    )
    command = [
        "ffmpeg",
        "-hide_banner",
        "-i",
        str(path),
        "-t",
        "0.25",
        "-af",
        audio_filter,
        "-f",
        "null",
        "-",
    ]
    completed = subprocess.run(command, capture_output=True, text=True)
    for line in completed.stderr.splitlines():
        if "mean_volume:" in line:
            volume_text = line.split("mean_volume:", 1)[1]
            volume_text = volume_text.replace("dB", "")
            return float(volume_text.strip())
    raise AssertionError(completed.stderr)
