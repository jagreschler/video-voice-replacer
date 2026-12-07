import av
from faster_whisper import WhisperModel

from video_voice_replacer.errors import AudioUnreadable
from video_voice_replacer.sentence_splitter import split_into_sentences
from video_voice_replacer.transcript_word import TranscriptWord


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
        whisper_segments, _transcription_info = model.transcribe(
            str(audio_path),
            word_timestamps=True,
        )
        words = _words_from_segments(whisper_segments)
        segments = split_into_sentences(words)
        return segments


def _words_from_segments(whisper_segments):
    words = []
    for whisper_segment in whisper_segments:
        segment_words = whisper_segment.words
        if segment_words is None:
            continue
        for whisper_word in segment_words:
            word = TranscriptWord(
                start=float(whisper_word.start),
                end=float(whisper_word.end),
                text=whisper_word.word,
            )
            words.append(word)
    return words
