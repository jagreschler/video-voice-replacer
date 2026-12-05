import array
import io
import wave

from video_voice_replacer.mock_speech_client import MockSpeechClient


def test_mock_clip_is_audible():
    client = MockSpeechClient()
    samples = _samples(client.synthesize("hello"))

    assert _peak(samples) > 3000


def test_mock_clip_oscillates():
    client = MockSpeechClient()
    samples = _samples(client.synthesize("hello"))

    assert _rising_crossings(samples) > 50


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
    samples = _samples(client.synthesize("hello"))
    midpoint = len(samples) // 2
    middle = _peak(samples[midpoint - 40 : midpoint + 40])

    assert abs(samples[0]) < 400
    assert abs(samples[-1]) < 400
    assert middle > 3000
    assert abs(samples[2]) < middle / 5


def test_neighboring_mock_lines_use_different_pitches():
    client = MockSpeechClient()
    first = _samples(client.synthesize("one"))
    second = _samples(client.synthesize("two"))
    first_crossings = _rising_crossings(first)
    second_crossings = _rising_crossings(second)
    ratio = max(first_crossings, second_crossings) / min(first_crossings, second_crossings)

    assert first_crossings > 50
    assert second_crossings > 50
    assert ratio > 1.2


def _samples(wav_bytes):
    wav_file = wave.open(io.BytesIO(wav_bytes), "rb")
    try:
        frames = wav_file.readframes(wav_file.getnframes())
    finally:
        wav_file.close()
    samples = array.array("h")
    samples.frombytes(frames)
    return samples


def _peak(samples):
    loudest = 0
    for sample in samples:
        level = abs(sample)
        if level > loudest:
            loudest = level
    return loudest


def _rising_crossings(samples):
    count = 0
    previous = 0
    for sample in samples:
        if previous <= 0 and sample > 0:
            count = count + 1
        previous = sample
    return count
