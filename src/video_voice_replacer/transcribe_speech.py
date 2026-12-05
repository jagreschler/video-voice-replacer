import json
from pathlib import Path

import av

from video_voice_replacer.errors import AudioUnreadable, TranscriptionFailed
from video_voice_replacer.events import EVENT_SPEECH_TRANSCRIBED


class TranscribeSpeech:
    def __init__(self, *, audio_path, output_path, event_bus, transcriber):
        self.audio_path = str(audio_path)
        self.output_path = str(output_path)
        self.event_bus = event_bus
        self.transcriber = transcriber

    def call(self):
        self._require_readable_audio()
        segments = self._read_segments()
        ordered_segments = sorted(segments, key=_segment_time)
        self._write_transcript(ordered_segments)
        self.event_bus.publish(
            EVENT_SPEECH_TRANSCRIBED,
            audio_path=self.audio_path,
            output_path=self.output_path,
        )

    def _require_readable_audio(self):
        path = Path(self.audio_path)
        if not path.exists():
            raise AudioUnreadable(
                f"This audio file does not exist: {self.audio_path}"
            )
        try:
            with path.open("rb") as audio_file:
                audio_file.read(1)
        except OSError as error:
            raise AudioUnreadable(
                f"Could not read this audio file: {self.audio_path}"
            ) from error

    def _read_segments(self):
        try:
            segments = self.transcriber.transcribe(self.audio_path)
        except av.error.InvalidDataError as error:
            raise AudioUnreadable(
                f"Could not read this audio file: {self.audio_path}"
            ) from error
        except Exception as error:
            raise TranscriptionFailed(
                f"Could not transcribe {self.audio_path}: {error}"
            ) from error
        return segments

    def _write_transcript(self, segments):
        records = []
        for segment in segments:
            record = {
                "start": segment.start,
                "end": segment.end,
                "text": segment.text,
            }
            records.append(record)
        transcript_text = json.dumps(records, indent=2, ensure_ascii=False)
        transcript_text = transcript_text + "\n"
        output_file = Path(self.output_path)
        output_file.write_text(transcript_text, encoding="utf-8")


def _segment_time(segment):
    return (segment.start, segment.end)
