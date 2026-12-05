import wave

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
from video_voice_replacer.errors import AudioUnreadable
from video_voice_replacer.events import EVENT_VIDEO_AUDIO_REPLACED, EventBus
from video_voice_replacer.replace_video_audio import ReplaceVideoAudio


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


def _write_wide_wav(path):
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(6)
        wav_file.setsampwidth(2)
        wav_file.setframerate(48000)
        wav_file.writeframes(b"\x00\x00" * 6 * 100)
