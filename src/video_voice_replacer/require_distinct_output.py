from pathlib import Path

from video_voice_replacer.errors import OutputMatchesInput


class RequireDistinctOutput:
    def __init__(
        self,
        *,
        output_path,
        video_path,
        audio_path,
        background_path=None,
        original_path=None,
    ):
        self.output_path = output_path
        self.video_path = video_path
        self.audio_path = audio_path
        self.background_path = background_path
        self.original_path = original_path

    def call(self):
        video_message = (
            "The output path is the same as the input video: "
            f"{self.video_path}"
        )
        self._reject(self.video_path, video_message)
        voice_message = (
            "The output path is the same as the new voice audio: "
            f"{self.audio_path}"
        )
        self._reject(self.audio_path, voice_message)
        if self.background_path is not None:
            background_message = (
                "The output path is the same as the background audio: "
                f"{self.background_path}"
            )
            self._reject(self.background_path, background_message)
        if self.original_path is None:
            return
        original_message = (
            "The output path is the same as the original voice: "
            f"{self.original_path}"
        )
        self._reject(self.original_path, original_message)

    def _reject(self, input_path, message):
        input_file = Path(input_path)
        output_file = Path(self.output_path)
        same_path = input_file.resolve() == output_file.resolve()
        both_exist = input_file.exists() and output_file.exists()
        same_file = both_exist and input_file.samefile(output_file)
        if same_path or same_file:
            raise OutputMatchesInput(message)
