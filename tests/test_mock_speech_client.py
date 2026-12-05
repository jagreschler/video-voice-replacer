import io
import wave

from tests.audio_probe import peak, rising_crossings, samples_from_wav_bytes
from video_voice_replacer.mock_speech_client import MockSpeechClient


def test_mock_clip_is_audible():
    client = MockSpeechClient()
    samples = samples_from_wav_bytes(client.synthesize("hello"))

    assert peak(samples) > 3000


def test_mock_clip_oscillates():
    client = MockSpeechClient()
    samples = samples_from_wav_bytes(client.synthesize("hello"))

    assert rising_crossings(samples) > 50


def test_mock_clip_lasts_long_enough_to_hear():
    client = MockSpeechClient()
    wav_bytes = client.synthesize("hello")
    wav_file = wave.open(io.BytesIO(wav_bytes), "rb")
    try:
        duration = wav_file.getnframes() / wav_file.getframerate()
        channel_count = wav_file.getnchannels()
        sample_width = wav_file.getsampwidth()
        sample_rate = wav_file.getframerate()
    finally:
        wav_file.close()

    assert duration >= 0.3
    assert duration <= 0.5
    assert channel_count == 1
    assert sample_width == 2
    assert sample_rate == 16000


def test_mock_clip_fades_in_and_out():
    client = MockSpeechClient()
    samples = samples_from_wav_bytes(client.synthesize("hello"))
    midpoint = len(samples) // 2
    middle = peak(samples[midpoint - 40 : midpoint + 40])

    assert abs(samples[0]) < 400
    assert abs(samples[-1]) < 400
    assert middle > 3000
    assert abs(samples[2]) < middle / 5


def test_neighboring_mock_lines_use_different_pitches():
    client = MockSpeechClient()
    first = samples_from_wav_bytes(client.synthesize("one"))
    second = samples_from_wav_bytes(client.synthesize("two"))
    first_crossings = rising_crossings(first)
    second_crossings = rising_crossings(second)
    ratio = max(first_crossings, second_crossings) / min(first_crossings, second_crossings)

    assert first_crossings > 50
    assert second_crossings > 50
    assert ratio > 1.2
