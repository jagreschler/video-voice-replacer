from pathlib import Path

from video_voice_replacer.errors import AudioUnreadable, VideoUnreadable
from video_voice_replacer.require_distinct_output import RequireDistinctOutput
from video_voice_replacer.require_original_voice import RequireOriginalVoice


class RequireReplaceInputs:
    def __init__(
        self,
        *,
        video_path,
        audio_path,
        output_path,
        background_path=None,
        original_path=None,
        loudness_reference_path=None,
    ):
        self.video_path = video_path
        self.audio_path = audio_path
        self.output_path = output_path
        self.background_path = background_path
        self.original_path = original_path
        self.loudness_reference_path = loudness_reference_path

    def call(self):
        self._require_output_differs()
        self._require_video()
        self._require_audio()
        self._require_background()
        self._require_original()
        self._require_loudness_reference()

    def _require_output_differs(self):
        command = RequireDistinctOutput(
            output_path=self.output_path,
            video_path=self.video_path,
            audio_path=self.audio_path,
            background_path=self.background_path,
            original_path=self.original_path,
        )
        command.call()

    def _require_video(self):
        self._require_present(
            self.video_path,
            f"This video file does not exist: {self.video_path}",
            VideoUnreadable,
        )

    def _require_audio(self):
        self._require_present(
            self.audio_path,
            f"This audio file does not exist: {self.audio_path}",
            AudioUnreadable,
        )

    def _require_background(self):
        if self.background_path is None:
            return
        self._require_present(
            self.background_path,
            "This background file does not exist: "
            f"{self.background_path}",
            AudioUnreadable,
        )

    def _require_original(self):
        command = RequireOriginalVoice(original_path=self.original_path)
        command.call()

    def _require_loudness_reference(self):
        if self.loudness_reference_path is None:
            return
        self._require_present(
            self.loudness_reference_path,
            "This loudness reference file does not exist: "
            f"{self.loudness_reference_path}",
            AudioUnreadable,
        )

    def _require_present(self, path, message, error_type):
        media_file = Path(path)
        if not media_file.exists():
            raise error_type(message)
