import pytest

from tests.sample_videos import write_tone
from video_voice_replacer.errors import (
    AudioReplaceFailed,
    AudioUnreadable,
    MissingFfmpeg,
    VideoUnreadable,
)
from video_voice_replacer.events import EVENT_VIDEO_AUDIO_REPLACED, EventBus
from video_voice_replacer.replace_video_audio import ReplaceVideoAudio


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
