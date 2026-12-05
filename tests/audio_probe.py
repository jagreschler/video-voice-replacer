import array
import io
import struct
import wave
from pathlib import Path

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


def read_float_samples(path):
    audio_bytes = Path(path).read_bytes()
    offset = 12
    audio_format = None
    sample_rate = None
    bits_per_sample = None
    data = None
    while offset + 8 <= len(audio_bytes):
        chunk_name = audio_bytes[offset:offset + 4]
        chunk_size = struct.unpack_from("<I", audio_bytes, offset + 4)[0]
        chunk_start = offset + 8
        chunk = audio_bytes[chunk_start:chunk_start + chunk_size]
        if chunk_name == b"fmt ":
            audio_format, _channels, sample_rate, _byte_rate, _block_align, bits_per_sample = struct.unpack_from(
                "<HHIIHH",
                chunk,
            )
        if chunk_name == b"data":
            data = chunk
        offset = chunk_start + chunk_size
        if chunk_size % 2 == 1:
            offset = offset + 1
    if audio_format != 3 or bits_per_sample != 32 or data is None:
        raise ValueError(f"Expected a 32-bit float WAV: {path}")
    sample_count = len(data) // 4
    samples = struct.unpack("<" + ("f" * sample_count), data)
    return samples, sample_rate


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
