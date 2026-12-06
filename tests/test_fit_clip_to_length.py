import pytest

from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.fit_clip_to_length import FitClipToLength
from video_voice_replacer.mock_speech_client import MockSpeechClient
from video_voice_replacer.wav_file import WavClip, read_wav_clip


def test_fitted_clip_length_is_near_the_target():
    clip = _clip(duration_seconds=1.0)
    command = FitClipToLength(clip=clip, target_seconds=0.8)

    fitted = command.call()

    fitted_seconds = fitted.frame_count / fitted.sample_rate
    assert abs(fitted_seconds - 0.8) < 0.03
    assert fitted.sample_rate == clip.sample_rate
    assert fitted.channel_count == clip.channel_count
    assert fitted.sample_width == clip.sample_width
    assert command.fitted
    assert not command.hit_speed_limit


def test_a_close_clip_is_not_changed():
    clip = _clip(duration_seconds=1.0)
    command = FitClipToLength(clip=clip, target_seconds=1.04)

    fitted = command.call()

    assert fitted.frames == clip.frames
    assert fitted.frame_count == clip.frame_count
    assert not command.fitted
    assert not command.hit_speed_limit


def test_an_unsupported_sample_width_names_the_width():
    clip = WavClip(
        channel_count=1,
        sample_width=5,
        sample_rate=16000,
        frame_count=1600,
        frames=b"",
    )
    command = FitClipToLength(clip=clip, target_seconds=0.05)

    with pytest.raises(SpeechFailed, match="unsupported sample width 5 bytes"):
        command.call()


def _clip(duration_seconds):
    client = MockSpeechClient(duration_seconds=duration_seconds)
    wav_bytes = client.synthesize("hello")
    clip = read_wav_clip(wav_bytes)
    return clip
