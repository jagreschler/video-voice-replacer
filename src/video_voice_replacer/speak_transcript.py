from pathlib import Path

from video_voice_replacer.events import EVENT_SPEECH_SYNTHESIZED
from video_voice_replacer.speech_cost import estimate_speech_cost
from video_voice_replacer.transcript_file import read_transcript
from video_voice_replacer.wav_file import read_wav_clip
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
    ):
        self.transcript_path = str(transcript_path)
        self.output_path = str(output_path)
        self.event_bus = event_bus
        self.speech_client = speech_client
        self.confirmer = confirmer
        self.voice_id = voice_id

    def call(self):
        segments = read_transcript(self.transcript_path)
        cost = estimate_speech_cost(segments)
        confirmed = self.confirmer(
            voice_id=self.voice_id,
            character_count=cost.character_count,
            estimated_dollars=cost.estimated_dollars,
        )
        if not confirmed:
            return None
        clips = self._synthesize_in_order(segments)
        timeline = build_wav_timeline(segments, clips)
        output_file = Path(self.output_path)
        output_file.write_bytes(timeline.wav_bytes)
        self.event_bus.publish(
            EVENT_SPEECH_SYNTHESIZED,
            output_path=self.output_path,
        )
        return timeline

    def _synthesize_in_order(self, segments):
        clips = []
        for segment in segments:
            wav_bytes = self.speech_client.synthesize(segment.text)
            clip = read_wav_clip(wav_bytes)
            clips.append(clip)
        return clips
