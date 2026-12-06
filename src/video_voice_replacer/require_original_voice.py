from pathlib import Path

from video_voice_replacer.errors import AudioUnreadable, OutputMatchesInput


class RequireOriginalVoice:
    def __init__(self, *, original_path, output_path):
        self.original_path = original_path
        self.output_path = output_path

    def call(self):
        if self.original_path is None:
            return
        self._require_distinct_output()
        self._require_readable()

    def _require_distinct_output(self):
        original_file = Path(self.original_path)
        output_file = Path(self.output_path)
        same_path = original_file.resolve() == output_file.resolve()
        both_exist = original_file.exists() and output_file.exists()
        same_file = both_exist and original_file.samefile(output_file)
        if same_path or same_file:
            raise OutputMatchesInput(
                "The output path is the same as the original voice: "
                f"{self.original_path}"
            )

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
