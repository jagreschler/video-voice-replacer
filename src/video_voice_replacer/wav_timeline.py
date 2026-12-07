from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.time_label import format_time_label
from video_voice_replacer.wav_file import encode_wav


class LineShift:
    def __init__(self, *, start, seconds):
        self.start = start
        self.seconds = seconds


class WavTimeline:
    def __init__(self, *, wav_bytes, shifts):
        self.wav_bytes = wav_bytes
        self.shifts = shifts


def build_wav_timeline(segments, clips):
    if len(clips) == 0:
        wav_bytes = encode_wav(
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
    wav_bytes = encode_wav(
        frames=bytes(timeline_bytes),
        channel_count=first_clip.channel_count,
        sample_width=first_clip.sample_width,
        sample_rate=sample_rate,
    )
    timeline = WavTimeline(wav_bytes=wav_bytes, shifts=shifts)
    return timeline


def format_line_shift(shift):
    clock = format_time_label(shift.start)
    amount = f"{shift.seconds:.1f}"
    message = f"Line at {clock} ran long; later lines shifted by {amount}s."
    return message


def shift_is_visible(shift):
    amount = f"{shift.seconds:.1f}"
    visible = amount != "0.0"
    return visible


def _require_same_format(clip, first_clip):
    same_channels = clip.channel_count == first_clip.channel_count
    same_width = clip.sample_width == first_clip.sample_width
    same_rate = clip.sample_rate == first_clip.sample_rate
    if same_channels and same_width and same_rate:
        return
    raise SpeechFailed("Could not line up the speech audio.")
