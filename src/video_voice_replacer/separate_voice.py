from pathlib import Path

from video_voice_replacer.errors import (
    AudioUnreadable,
    MissingFfmpeg,
    OutputMatchesInput,
    VoiceSeparationFailed,
)
from video_voice_replacer.events import EVENT_VOICE_SEPARATED
from video_voice_replacer.ffmpeg_runner import remove_partial_output


class SeparateVoice:
    def __init__(self, *, audio_path, voice_path, background_path, event_bus, separator):
        self.audio_path = str(audio_path)
        self.voice_path = str(voice_path)
        self.background_path = str(background_path)
        self.event_bus = event_bus
        self.separator = separator

    def call(self):
        self._require_distinct_outputs()
        self._require_readable_audio()
        stems = self._read_stems()
        self._write_stems(stems)
        self.event_bus.publish(
            EVENT_VOICE_SEPARATED,
            audio_path=self.audio_path,
            voice_path=self.voice_path,
            background_path=self.background_path,
        )

    def _require_distinct_outputs(self):
        self._reject_same_file(
            self.voice_path,
            self.background_path,
            "The voice file and the background file are the same path: "
            f"{self.voice_path}",
        )
        self._reject_same_file(
            self.audio_path,
            self.voice_path,
            "The voice file is the same as the input audio: "
            f"{self.audio_path}",
        )
        self._reject_same_file(
            self.audio_path,
            self.background_path,
            "The background file is the same as the input audio: "
            f"{self.audio_path}",
        )

    def _reject_same_file(self, left_path, right_path, message):
        left = Path(left_path)
        right = Path(right_path)
        same_path = left.resolve() == right.resolve()
        both_exist = left.exists() and right.exists()
        same_file = both_exist and left.samefile(right)
        if same_path or same_file:
            raise OutputMatchesInput(message)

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

    def _read_stems(self):
        try:
            stems = self.separator.separate(self.audio_path)
        except (AudioUnreadable, MissingFfmpeg):
            raise
        except Exception as error:
            raise VoiceSeparationFailed(
                f"Could not separate the voice in {self.audio_path}: {error}"
            ) from error
        return stems

    def _write_stems(self, stems):
        voice_file = Path(self.voice_path)
        background_file = Path(self.background_path)
        try:
            voice_file.write_bytes(stems.voice_wav)
            background_file.write_bytes(stems.background_wav)
        except OSError as error:
            remove_partial_output(self.voice_path)
            remove_partial_output(self.background_path)
            raise VoiceSeparationFailed(
                f"Could not separate the voice in {self.audio_path}: {error}"
            ) from error
