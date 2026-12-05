import struct

from tests.audio_probe import constant_wav_bytes, samples_from_wav_bytes
from video_voice_replacer.transcript_segment import TranscriptSegment
from video_voice_replacer.wav_file import read_wav_clip
from video_voice_replacer.wav_timeline import build_wav_timeline


def test_a_wav_with_an_unknown_length_is_as_long_as_its_real_audio():
    real_frame_count = 100
    sample_rate = 24000
    wav_bytes = constant_wav_bytes(1000, frame_count=real_frame_count, sample_rate=sample_rate)
    streamed_wav = unknown_length_wav(wav_bytes)

    clip = read_wav_clip(streamed_wav)

    assert clip.frame_count == real_frame_count

    segment = TranscriptSegment(start=0.0, end=real_frame_count / sample_rate, text="hello")
    timeline = build_wav_timeline([segment], [clip])
    samples = samples_from_wav_bytes(timeline.wav_bytes)
    assert len(samples) == real_frame_count


def unknown_length_wav(wav_bytes):
    patched = bytearray(wav_bytes)
    struct.pack_into("<I", patched, 4, 0xFFFFFFFF)
    data_header = patched.find(b"data")
    struct.pack_into("<I", patched, data_header + 4, 0xFFFFFFFF)
    streamed_wav = bytes(patched)
    return streamed_wav
