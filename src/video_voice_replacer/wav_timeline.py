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


class LineShift:
    def __init__(self, *, start, seconds):
        self.start = start
        self.seconds = seconds


class WavTimeline:
    def __init__(self, *, wav_bytes, shifts):
        self.wav_bytes = wav_bytes
        self.shifts = shifts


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


def build_wav_timeline(segments, clips):
    if len(clips) == 0:
        wav_bytes = _encode_wav(
            frames=b"",
            channel_count=1,
            sample_width=2,
            sample_rate=24000,
        )
        timeline = WavTimeline(wav_bytes=wav_bytes, shifts=[])
        return timeline
    first_clip = clips[0]
    sample_rate = first_clip.sample_rate
    frame_width = first_clip.sample_width * first_clip.channel_count
    audio_end = 0
    timeline_end = 0
    placements = []
    shifts = []
    previous_start = None
    for segment, clip in zip(segments, clips):
        _require_same_format(clip, first_clip)
        start_frame = round(segment.start * sample_rate)
        if start_frame < 0:
            start_frame = 0
        if start_frame < audio_end:
            shift_frames = audio_end - start_frame
            shift_seconds = shift_frames / sample_rate
            shift = LineShift(start=previous_start, seconds=shift_seconds)
            shifts.append(shift)
            start_frame = audio_end
        placements.append((start_frame, clip.frames))
        clip_end = start_frame + clip.frame_count
        if clip_end > audio_end:
            audio_end = clip_end
        segment_end_frame = round(segment.end * sample_rate)
        if segment_end_frame > timeline_end:
            timeline_end = segment_end_frame
        if clip_end > timeline_end:
            timeline_end = clip_end
        previous_start = segment.start
    timeline_bytes = bytearray(timeline_end * frame_width)
    for start_frame, frames in placements:
        offset = start_frame * frame_width
        end = offset + len(frames)
        timeline_bytes[offset:end] = frames
    wav_bytes = _encode_wav(
        frames=bytes(timeline_bytes),
        channel_count=first_clip.channel_count,
        sample_width=first_clip.sample_width,
        sample_rate=sample_rate,
    )
    timeline = WavTimeline(wav_bytes=wav_bytes, shifts=shifts)
    return timeline


def format_line_shift(shift):
    clock = _format_clock(shift.start)
    amount = f"{shift.seconds:.1f}"
    message = f"Line at {clock} ran long; later lines shifted by {amount}s."
    return message


def _require_same_format(clip, first_clip):
    same_channels = clip.channel_count == first_clip.channel_count
    same_width = clip.sample_width == first_clip.sample_width
    same_rate = clip.sample_rate == first_clip.sample_rate
    if same_channels and same_width and same_rate:
        return
    raise SpeechFailed("Could not line up the speech audio.")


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


def _format_clock(seconds):
    tenths = round(seconds * 10)
    if tenths < 0:
        tenths = 0
    minutes = tenths // 600
    rest = tenths % 600
    whole_seconds = rest // 10
    fraction = rest % 10
    return f"{minutes}:{whole_seconds:02d}.{fraction}"
