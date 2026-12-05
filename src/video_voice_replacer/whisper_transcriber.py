import av
from faster_whisper import WhisperModel

from video_voice_replacer.errors import AudioUnreadable
from video_voice_replacer.transcript_segment import TranscriptSegment


class WhisperTranscriber:
    def __init__(self, model_name="base"):
        self.model_name = model_name

    def transcribe(self, audio_path):
        try:
            segments = self._read_whisper_segments(audio_path)
        except av.error.InvalidDataError as error:
            raise AudioUnreadable(
                f"Could not read this audio file: {audio_path}"
            ) from error
        return segments

    def _read_whisper_segments(self, audio_path):
        model = WhisperModel(
            self.model_name,
            device="cpu",
            compute_type="int8",
        )
        whisper_segments, _transcription_info = model.transcribe(str(audio_path))
        segments = []
        for whisper_segment in whisper_segments:
            text = whisper_segment.text.strip()
            segment = TranscriptSegment(
                start=float(whisper_segment.start),
                end=float(whisper_segment.end),
                text=text,
            )
            segments.append(segment)
        return segments
