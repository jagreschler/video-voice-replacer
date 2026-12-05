import io
import wave

from video_voice_replacer.errors import SpeechFailed


class WavClip:
    def __init__(
        self,
        *,
        channel_count,
        sample_width,
        sample_rate,
        frame_count,
        frames,
    ):
        self.channel_count = channel_count
        self.sample_width = sample_width
        self.sample_rate = sample_rate
        self.frame_count = frame_count
        self.frames = frames


def read_wav_clip(wav_bytes):
    buffer = io.BytesIO(wav_bytes)
    try:
        wav_file = wave.open(buffer, "rb")
    except wave.Error as error:
        raise SpeechFailed("Could not read the speech audio.") from error
    try:
        channel_count = wav_file.getnchannels()
        sample_width = wav_file.getsampwidth()
        sample_rate = wav_file.getframerate()
        frame_count = wav_file.getnframes()
        frames = wav_file.readframes(frame_count)
    finally:
        wav_file.close()
    clip = WavClip(
        channel_count=channel_count,
        sample_width=sample_width,
        sample_rate=sample_rate,
        frame_count=frame_count,
        frames=frames,
    )
    return clip


def _encode_wav(*, frames, channel_count, sample_width, sample_rate):
    buffer = io.BytesIO()
    wav_file = wave.open(buffer, "wb")
    try:
        wav_file.setnchannels(channel_count)
        wav_file.setsampwidth(sample_width)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(frames)
    finally:
        wav_file.close()
    wav_bytes = buffer.getvalue()
    return wav_bytes
