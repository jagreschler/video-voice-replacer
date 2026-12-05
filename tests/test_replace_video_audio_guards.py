import os
from pathlib import Path

import pytest

from tests.sample_videos import write_tone
from video_voice_replacer.errors import OutputMatchesInput
from video_voice_replacer.events import EVENT_VIDEO_AUDIO_REPLACED, EventBus
from video_voice_replacer.replace_video_audio import ReplaceVideoAudio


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
