from pathlib import Path

from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.events import EVENT_LINES_FITTED, EVENT_SPEECH_SYNTHESIZED
from video_voice_replacer.resolve_voice import voice_label
from video_voice_replacer.speech_cost import estimate_speech_cost
from video_voice_replacer.transcript_file import read_transcript
from video_voice_replacer.transcript_segment import (
    BLANK_TRANSCRIPT_MESSAGE,
    every_segment_is_blank,
    segment_text_is_blank,
)
from video_voice_replacer.wav_file import read_wav_clip, silent_clip
from video_voice_replacer.wav_timeline import build_wav_timeline


class SpeakTranscript:
    def __init__(
        self,
        *,
        transcript_path,
        output_path,
        event_bus,
        speech_client,
        confirmer,
        voice_id,
        resolve_voice=None,
        fit_clip=None,
    ):
        self.transcript_path = str(transcript_path)
        self.output_path = str(output_path)
        self.event_bus = event_bus
        self.speech_client = speech_client
        self.confirmer = confirmer
        self.voice_id = voice_id
        self.resolve_voice = resolve_voice
        self.fit_clip = fit_clip
        self.fitted_count = 0
        self.limit_count = 0

    def call(self):
        segments = read_transcript(self.transcript_path)
        if every_segment_is_blank(segments):
            raise SpeechFailed(BLANK_TRANSCRIPT_MESSAGE)
        resolved_id = self.voice_id
        if self.resolve_voice is not None:
            resolved_id = self.resolve_voice.call()
            self.speech_client.voice_id = resolved_id
        label = voice_label(typed=self.voice_id, resolved_id=resolved_id)
        cost = estimate_speech_cost(segments)
        confirmed = self.confirmer(
            voice_id=label,
            character_count=cost.character_count,
            estimated_dollars=cost.estimated_dollars,
        )
        if not confirmed:
            return None
        clips = self._clips_for_segments(segments)
        timeline = build_wav_timeline(segments, clips)
        output_file = Path(self.output_path)
        output_file.write_bytes(timeline.wav_bytes)
        self.event_bus.publish(
            EVENT_SPEECH_SYNTHESIZED,
            output_path=self.output_path,
        )
        self._publish_fit()
        return timeline

    def _clips_for_segments(self, segments):
        spoken = []
        for segment in segments:
            if segment_text_is_blank(segment):
                continue
            wav_bytes = self.speech_client.synthesize(segment.text)
            clip = read_wav_clip(wav_bytes)
            fitted_clip = self._fit_line(segment, clip)
            spoken.append(fitted_clip)
        clips = _clips_with_silence(segments, spoken)
        return clips

    def _fit_line(self, segment, clip):
        if self.fit_clip is None:
            return clip
        target_seconds = segment.end - segment.start
        command = self.fit_clip(clip=clip, target_seconds=target_seconds)
        fitted_clip = command.call()
        if command.fitted:
            self.fitted_count = self.fitted_count + 1
        if command.hit_speed_limit:
            self.limit_count = self.limit_count + 1
        return fitted_clip

    def _publish_fit(self):
        if self.fit_clip is None:
            return
        self.event_bus.publish(
            EVENT_LINES_FITTED,
            fitted_count=self.fitted_count,
            limit_count=self.limit_count,
        )


def _clips_with_silence(segments, spoken):
    template = spoken[0]
    clips = []
    spoken_index = 0
    for segment in segments:
        if segment_text_is_blank(segment):
            clip = silent_clip(template)
        else:
            clip = spoken[spoken_index]
            spoken_index = spoken_index + 1
        clips.append(clip)
    return clips
