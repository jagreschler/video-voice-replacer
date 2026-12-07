from pathlib import Path

from video_voice_replacer.errors import AudioUnreadable


class RequireOriginalVoice:
    def __init__(self, *, original_path):
        self.original_path = original_path

    def call(self):
        if self.original_path is None:
            return
        self._require_readable()

    def _require_readable(self):
        original_file = Path(self.original_path)
        if not original_file.exists():
            raise AudioUnreadable(
                "This original voice file does not exist: "
                f"{self.original_path}"
            )
        try:
            with original_file.open("rb") as audio_file:
                audio_file.read(1)
        except OSError as error:
            raise AudioUnreadable(
                "Could not read this original voice file: "
                f"{self.original_path}"
            ) from error
