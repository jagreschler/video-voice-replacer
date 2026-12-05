from video_voice_replacer.events import EVENT_TRANSCRIPT_SAVED
from video_voice_replacer.transcript_file import write_transcript


class SaveTranscript:
    def __init__(self, *, output_path, segments, event_bus):
        self.output_path = str(output_path)
        self.segments = segments
        self.event_bus = event_bus

    def call(self):
        write_transcript(self.output_path, self.segments)
        self.event_bus.publish(
            EVENT_TRANSCRIPT_SAVED,
            output_path=self.output_path,
        )
