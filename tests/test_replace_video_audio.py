import os
import subprocess
import wave
from pathlib import Path

import pytest

from tests.media_probe import (
    count_streams,
    measure_band_rms,
    measure_duration,
    stream_codec_name,
    stream_duration,
    video_stream_md5,
)
from tests.sample_videos import write_tone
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
    write_tone(voice_path, frequency=880, seconds=0.3)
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
    assert video_stream_md5(output_path) == video_stream_md5(video_path)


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
    assert "background_path" not in event_details


def test_call_refuses_to_overwrite_the_input_video(talking_video, tmp_path, monkeypatch):
    voice_path = tmp_path / "voice.wav"
    write_tone(voice_path, frequency=880, seconds=0.3)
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
    write_tone(voice_path, frequency=880, seconds=0.3)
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
    write_tone(voice_path, frequency=880, seconds=0.3)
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
    write_tone(voice_path, frequency=880, seconds=0.3)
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


class _Mix:
    def __init__(
        self,
        video_path,
        voice_path,
        background_path,
        output_path,
        original_video_bytes,
        original_background_bytes,
        events,
    ):
        self.video_path = video_path
        self.voice_path = voice_path
        self.background_path = background_path
        self.output_path = output_path
        self.original_video_bytes = original_video_bytes
        self.original_background_bytes = original_background_bytes
        self.events = events


@pytest.fixture
def mixed_replacement(talking_video, tmp_path):
    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "background.wav"
    output_path = tmp_path / "mixed.mp4"
    write_tone(
        voice_path,
        frequency=2000,
        seconds=0.3,
        sample_rate=16000,
        channel_count=1,
        codec="pcm_s16le",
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
    original_video_bytes = talking_video.read_bytes()
    original_background_bytes = background_path.read_bytes()
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VIDEO_AUDIO_REPLACED, received_events.append)
    command = ReplaceVideoAudio(
        video_path=talking_video,
        audio_path=voice_path,
        output_path=output_path,
        background_path=background_path,
        event_bus=event_bus,
    )
    command.call()
    return _Mix(
        video_path=talking_video,
        voice_path=voice_path,
        background_path=background_path,
        output_path=output_path,
        original_video_bytes=original_video_bytes,
        original_background_bytes=original_background_bytes,
        events=received_events,
    )


def test_call_keeps_an_audio_track_as_long_as_the_video(mixed_replacement):
    output_path = mixed_replacement.output_path
    video_duration = stream_duration(mixed_replacement.video_path, "v:0")
    voice_duration = measure_duration(mixed_replacement.voice_path)
    audio_duration = stream_duration(output_path, "a:0")
    duration_gap = abs(audio_duration - video_duration)

    assert voice_duration < video_duration / 2
    assert count_streams(output_path, "a") == 1
    assert stream_codec_name(output_path, "a:0") == "aac"
    assert duration_gap < 0.05


def test_call_keeps_the_background_tone_level(mixed_replacement):
    background_level = measure_band_rms(mixed_replacement.background_path, 200, 0.9)
    output_level = measure_band_rms(mixed_replacement.output_path, 200, 0.9)
    level_gap = abs(output_level - background_level)

    assert level_gap < 2


def test_call_keeps_the_voice_audible(mixed_replacement):
    voice_in_output = measure_band_rms(mixed_replacement.output_path, 2000, 0.25)
    voice_in_background = measure_band_rms(
        mixed_replacement.background_path,
        2000,
        0.25,
    )

    assert voice_in_output > voice_in_background + 12


def test_call_copies_the_picture_when_a_background_is_mixed(mixed_replacement):
    output_path = mixed_replacement.output_path
    video_path = mixed_replacement.video_path

    assert video_stream_md5(output_path) == video_stream_md5(video_path)
    assert stream_codec_name(output_path, "v:0") == stream_codec_name(video_path, "v:0")


def test_call_leaves_the_inputs_unchanged_when_mixing(mixed_replacement):
    video_bytes = mixed_replacement.video_path.read_bytes()
    background_bytes = mixed_replacement.background_path.read_bytes()

    assert video_bytes == mixed_replacement.original_video_bytes
    assert background_bytes == mixed_replacement.original_background_bytes


def test_call_publishes_the_background_path(mixed_replacement):
    assert len(mixed_replacement.events) == 1
    event_details = mixed_replacement.events[0]
    assert event_details["video_path"] == str(mixed_replacement.video_path)
    assert event_details["audio_path"] == str(mixed_replacement.voice_path)
    assert event_details["output_path"] == str(mixed_replacement.output_path)
    assert event_details["background_path"] == str(mixed_replacement.background_path)


def test_call_stops_at_the_background_when_the_voice_is_longer(talking_video, tmp_path):
    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "background.wav"
    output_path = tmp_path / "mixed.mp4"
    write_tone(voice_path, frequency=2000, seconds=1.6, sample_rate=16000)
    write_tone(
        background_path,
        frequency=200,
        seconds=1,
        sample_rate=48000,
        channel_count=2,
        codec="pcm_f32le",
    )
    command = ReplaceVideoAudio(
        video_path=talking_video,
        audio_path=voice_path,
        output_path=output_path,
        background_path=background_path,
        event_bus=EventBus(),
    )
    command.call()
    video_duration = stream_duration(talking_video, "v:0")
    voice_duration = measure_duration(voice_path)
    audio_duration = stream_duration(output_path, "a:0")
    duration_gap = abs(audio_duration - video_duration)

    assert voice_duration > video_duration + 0.4
    assert duration_gap < 0.05


def test_call_raises_when_the_background_is_missing(talking_video, tmp_path):
    voice_path = tmp_path / "voice.wav"
    write_tone(voice_path, frequency=880, seconds=0.3)
    background_path = tmp_path / "missing-background.wav"
    output_path = tmp_path / "mixed.mp4"
    original_bytes = talking_video.read_bytes()
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VIDEO_AUDIO_REPLACED, received_events.append)
    command = ReplaceVideoAudio(
        video_path=talking_video,
        audio_path=voice_path,
        output_path=output_path,
        background_path=background_path,
        event_bus=event_bus,
    )

    with pytest.raises(AudioUnreadable, match="does not exist"):
        command.call()

    assert not output_path.exists()
    assert talking_video.read_bytes() == original_bytes
    assert received_events == []


def test_call_rejects_a_wide_background_with_no_layout(talking_video, tmp_path):
    voice_path = tmp_path / "voice.wav"
    write_tone(voice_path, frequency=880, seconds=0.3)
    background_path = tmp_path / "wide.wav"
    _write_wide_wav(background_path)
    output_path = tmp_path / "mixed.mp4"
    original_bytes = talking_video.read_bytes()
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VIDEO_AUDIO_REPLACED, received_events.append)
    command = ReplaceVideoAudio(
        video_path=talking_video,
        audio_path=voice_path,
        output_path=output_path,
        background_path=background_path,
        event_bus=event_bus,
    )

    with pytest.raises(AudioUnreadable, match="Only mono or stereo"):
        command.call()

    assert not output_path.exists()
    assert talking_video.read_bytes() == original_bytes
    assert received_events == []


def test_call_refuses_to_overwrite_the_background(talking_video, tmp_path, monkeypatch):
    voice_path = tmp_path / "voice.wav"
    write_tone(voice_path, frequency=880, seconds=0.3)
    background_path = tmp_path / "background.wav"
    write_tone(background_path, frequency=200, seconds=1, codec="pcm_f32le")
    original_bytes = background_path.read_bytes()
    link_path = tmp_path / "alias.wav"
    link_path.symlink_to(background_path)
    hard_link_path = tmp_path / "hard.wav"
    os.link(background_path, hard_link_path)
    monkeypatch.chdir(tmp_path)
    background_name = Path(background_path.name)
    output_paths = [
        background_name,
        background_path.resolve(),
        link_path,
        hard_link_path,
    ]

    for output_path in output_paths:
        received_events = []
        event_bus = EventBus()
        event_bus.subscribe(EVENT_VIDEO_AUDIO_REPLACED, received_events.append)
        command = ReplaceVideoAudio(
            video_path=talking_video,
            audio_path=voice_path,
            output_path=output_path,
            background_path=background_path,
            event_bus=event_bus,
        )
        with pytest.raises(OutputMatchesInput, match="same as the background"):
            command.call()
        assert received_events == []

    assert background_path.read_bytes() == original_bytes
    assert hard_link_path.read_bytes() == original_bytes


def test_call_refuses_to_overwrite_the_new_voice(talking_video, tmp_path, monkeypatch):
    voice_path = tmp_path / "voice.wav"
    write_tone(voice_path, frequency=880, seconds=0.3)
    original_bytes = voice_path.read_bytes()
    link_path = tmp_path / "alias.wav"
    link_path.symlink_to(voice_path)
    hard_link_path = tmp_path / "hard.wav"
    os.link(voice_path, hard_link_path)
    monkeypatch.chdir(tmp_path)
    voice_name = Path(voice_path.name)
    output_paths = [
        voice_name,
        voice_path.resolve(),
        link_path,
        hard_link_path,
    ]

    for output_path in output_paths:
        received_events = []
        event_bus = EventBus()
        event_bus.subscribe(EVENT_VIDEO_AUDIO_REPLACED, received_events.append)
        command = ReplaceVideoAudio(
            video_path=talking_video,
            audio_path=voice_path,
            output_path=output_path,
            event_bus=event_bus,
        )
        with pytest.raises(OutputMatchesInput, match="same as the new voice"):
            command.call()
        assert received_events == []

    assert voice_path.read_bytes() == original_bytes
    assert hard_link_path.read_bytes() == original_bytes


def _write_wide_wav(path):
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(6)
        wav_file.setsampwidth(2)
        wav_file.setframerate(48000)
        wav_file.writeframes(b"\x00\x00" * 6 * 100)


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
