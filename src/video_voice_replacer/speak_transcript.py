import io
import wave
from pathlib import Path

from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.events import EVENT_SPEECH_SYNTHESIZED
from video_voice_replacer.speech_cost import estimate_speech_cost
from video_voice_replacer.transcript_file import read_transcript


class SpeakTranscript:
    def __init__(
        self,
        *,
        transcript_path,
        output_path,
        event_bus,
        speech_client,
        confirmer,
    ):
        self.transcript_path = str(transcript_path)
        self.output_path = str(output_path)
        self.event_bus = event_bus
        self.speech_client = speech_client
        self.confirmer = confirmer

    def call(self):
        segments = read_transcript(self.transcript_path)
        cost = estimate_speech_cost(segments)
        confirmed = self.confirmer(
            character_count=cost.character_count,
            estimated_dollars=cost.estimated_dollars,
        )
        if not confirmed:
            return False
        clips = self._synthesize_in_order(segments)
        wav_bytes = _timeline_wav(segments, clips)
        output_file = Path(self.output_path)
        output_file.write_bytes(wav_bytes)
        self.event_bus.publish(
            EVENT_SPEECH_SYNTHESIZED,
            output_path=self.output_path,
        )
        return True

    def _synthesize_in_order(self, segments):
        clips = []
        for segment in segments:
            wav_bytes = self.speech_client.synthesize(segment.text)
            clip = _read_wav(wav_bytes)
            clips.append(clip)
        return clips


class _WavClip:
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


def _timeline_wav(segments, clips):
    if len(clips) == 0:
        return _encode_wav(
            frames=b"",
            channel_count=1,
            sample_width=2,
            sample_rate=24000,
        )
    first_clip = clips[0]
    sample_rate = first_clip.sample_rate
    frame_width = first_clip.sample_width * first_clip.channel_count
    end_frame = 0
    placements = []
    for segment, clip in zip(segments, clips):
        _require_same_format(clip, first_clip)
        start_frame = round(segment.start * sample_rate)
        if start_frame < 0:
            start_frame = 0
        segment_end_frame = round(segment.end * sample_rate)
        clip_end_frame = start_frame + clip.frame_count
        if segment_end_frame > end_frame:
            end_frame = segment_end_frame
        if clip_end_frame > end_frame:
            end_frame = clip_end_frame
        placements.append((start_frame, clip.frames))
    timeline = bytearray(end_frame * frame_width)
    for start_frame, frames in placements:
        offset = start_frame * frame_width
        end = offset + len(frames)
        timeline[offset:end] = frames
    wav_bytes = _encode_wav(
        frames=bytes(timeline),
        channel_count=first_clip.channel_count,
        sample_width=first_clip.sample_width,
        sample_rate=sample_rate,
    )
    return wav_bytes


def _require_same_format(clip, first_clip):
    same_channels = clip.channel_count == first_clip.channel_count
    same_width = clip.sample_width == first_clip.sample_width
    same_rate = clip.sample_rate == first_clip.sample_rate
    if same_channels and same_width and same_rate:
        return
    raise SpeechFailed("Could not line up the speech audio.")


def _read_wav(wav_bytes):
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
    clip = _WavClip(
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
