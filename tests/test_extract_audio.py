import pytest

from tests.media_probe import audio_stream_exists, measure_duration
from video_voice_replacer.events import EVENT_AUDIO_EXTRACTED, EventBus
from video_voice_replacer.errors import MissingFfmpeg, NoAudioTrack, VideoUnreadable
from video_voice_replacer.extract_audio import ExtractAudio


def test_call_writes_a_wav_as_long_as_the_video(talking_video, tmp_path):
    output_path = tmp_path / "talking.wav"
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_AUDIO_EXTRACTED, received_events.append)
    command = ExtractAudio(
        video_path=talking_video,
        output_path=output_path,
        event_bus=event_bus,
    )

    command.call()

    assert output_path.is_file()
    assert audio_stream_exists(output_path)
    video_duration = measure_duration(talking_video)
    wav_duration = measure_duration(output_path)
    duration_gap = abs(wav_duration - video_duration)
    # Decoding AAC adds a few dozen milliseconds of padding.
    assert duration_gap < 0.25
    assert len(received_events) == 1
    event_details = received_events[0]
    assert event_details["output_path"] == str(output_path)


def test_call_rejects_a_video_with_no_audio(silent_video, tmp_path):
    output_path = tmp_path / "silent.wav"
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_AUDIO_EXTRACTED, received_events.append)
    command = ExtractAudio(
        video_path=silent_video,
        output_path=output_path,
        event_bus=event_bus,
    )

    with pytest.raises(NoAudioTrack, match="no audio"):
        command.call()

    assert not output_path.exists()
    assert received_events == []


def test_call_raises_when_ffmpeg_is_missing(talking_video, tmp_path, monkeypatch):
    output_path = tmp_path / "talking.wav"
    empty_directory = tmp_path / "empty-bin"
    empty_directory.mkdir()
    monkeypatch.setenv("PATH", str(empty_directory))
    command = ExtractAudio(
        video_path=talking_video,
        output_path=output_path,
        event_bus=EventBus(),
    )

    with pytest.raises(MissingFfmpeg, match="ffmpeg"):
        command.call()


def test_call_rejects_a_file_that_is_not_a_video(tmp_path):
    video_path = tmp_path / "notes.txt"
    video_path.write_text("not a video")
    output_path = tmp_path / "notes.wav"
    command = ExtractAudio(
        video_path=video_path,
        output_path=output_path,
        event_bus=EventBus(),
    )

    with pytest.raises(VideoUnreadable, match="Could not read"):
        command.call()

    assert not output_path.exists()
