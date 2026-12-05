import array
import io
import wave

from video_voice_replacer.wav_file import encode_wav


def constant_wav_bytes(sample, frame_count=160, sample_rate=16000):
    frames = array.array("h", [sample] * frame_count)
    wav_bytes = encode_wav(
        frames=frames.tobytes(),
        channel_count=1,
        sample_width=2,
        sample_rate=sample_rate,
    )
    return wav_bytes


def read_samples(path):
    wav_file = wave.open(str(path), "rb")
    try:
        frames = wav_file.readframes(wav_file.getnframes())
        sample_rate = wav_file.getframerate()
    finally:
        wav_file.close()
    samples = array.array("h")
    samples.frombytes(frames)
    return samples, sample_rate


def samples_from_wav_bytes(wav_bytes):
    wav_file = wave.open(io.BytesIO(wav_bytes), "rb")
    try:
        frames = wav_file.readframes(wav_file.getnframes())
    finally:
        wav_file.close()
    samples = array.array("h")
    samples.frombytes(frames)
    return samples


def peak(samples):
    loudest = 0
    for sample in samples:
        level = abs(sample)
        if level > loudest:
            loudest = level
    return loudest


def rising_crossings(samples):
    count = 0
    previous = 0
    for sample in samples:
        if previous <= 0 and sample > 0:
            count = count + 1
        previous = sample
    return count


def slice_seconds(samples, sample_rate, start, end):
    start_index = round(start * sample_rate)
    end_index = round(end * sample_rate)
    window = samples[start_index:end_index]
    return window
