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


def silent_clip(template):
    clip = WavClip(
        channel_count=template.channel_count,
        sample_width=template.sample_width,
        sample_rate=template.sample_rate,
        frame_count=0,
        frames=b"",
    )
    return clip


def read_wav_clip(wav_bytes):
    try:
        clip = _clip_from_bytes(wav_bytes)
    except (wave.Error, EOFError) as error:
        raise SpeechFailed("xAI sent back audio I couldn't read.") from error
    return clip


def _clip_from_bytes(wav_bytes):
    buffer = io.BytesIO(wav_bytes)
    wav_file = wave.open(buffer, "rb")
    try:
        channel_count = wav_file.getnchannels()
        sample_width = wav_file.getsampwidth()
        sample_rate = wav_file.getframerate()
        frames = _read_all_frames(wav_file)
        frame_width = sample_width * channel_count
        frame_count = len(frames) // frame_width
        whole_length = frame_count * frame_width
        frames = frames[:whole_length]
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


def _read_all_frames(wav_file):
    piece_list = []
    piece = wav_file.readframes(4096)
    while len(piece) > 0:
        piece_list.append(piece)
        piece = wav_file.readframes(4096)
    frames = b"".join(piece_list)
    return frames


def encode_wav(*, frames, channel_count, sample_width, sample_rate):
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
