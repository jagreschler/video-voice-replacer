from pathlib import Path

from video_voice_replacer.audio_format_probe import AudioFormatProbe
from video_voice_replacer.build_replace_audio_command import BuildReplaceAudioCommand
from video_voice_replacer.require_original_voice import RequireOriginalVoice
from video_voice_replacer.errors import (
    AudioReplaceFailed,
    AudioUnreadable,
    OutputMatchesInput,
    VideoUnreadable,
)
from video_voice_replacer.events import EVENT_VIDEO_AUDIO_REPLACED
from video_voice_replacer.ffmpeg_runner import (
    read_failure_message,
    remove_partial_output,
    run_command,
)


class ReplaceVideoAudio:
    def __init__(
        self,
        *,
        video_path,
        audio_path,
        output_path,
        event_bus,
        background_path=None,
        original_path=None,
    ):
        self.video_path = str(video_path)
        self.audio_path = str(audio_path)
        self.output_path = str(output_path)
        self.event_bus = event_bus
        self.background_path = None
        if background_path is not None:
            self.background_path = str(background_path)
        self.original_path = None
        if original_path is not None:
            self.original_path = str(original_path)

    def call(self):
        self._require_output_differs_from_inputs()
        self._require_video_file()
        self._require_audio_file()
        self._require_background_file()
        self._require_original_file()
        self._write_replaced_video()
        self._publish_replaced()

    def _require_output_differs_from_inputs(self):
        video_message = (
            "The output path is the same as the input video: "
            f"{self.video_path}"
        )
        self._require_output_is_not_same_file_as(self.video_path, video_message)
        voice_message = (
            "The output path is the same as the new voice audio: "
            f"{self.audio_path}"
        )
        self._require_output_is_not_same_file_as(self.audio_path, voice_message)
        if self.background_path is not None:
            background_message = (
                "The output path is the same as the background audio: "
                f"{self.background_path}"
            )
            self._require_output_is_not_same_file_as(
                self.background_path,
                background_message,
            )

    def _require_output_is_not_same_file_as(self, input_path, message):
        input_file = Path(input_path)
        output_file = Path(self.output_path)
        same_path = input_file.resolve() == output_file.resolve()
        both_exist = input_file.exists() and output_file.exists()
        same_file = both_exist and input_file.samefile(output_file)
        if same_path or same_file:
            raise OutputMatchesInput(message)

    def _require_video_file(self):
        video_file = Path(self.video_path)
        if not video_file.exists():
            raise VideoUnreadable(
                f"This video file does not exist: {self.video_path}"
            )

    def _require_audio_file(self):
        audio_file = Path(self.audio_path)
        if not audio_file.exists():
            raise AudioUnreadable(
                f"This audio file does not exist: {self.audio_path}"
            )

    def _require_background_file(self):
        if self.background_path is None:
            return
        background_file = Path(self.background_path)
        if not background_file.exists():
            raise AudioUnreadable(
                "This background file does not exist: "
                f"{self.background_path}"
            )

    def _require_original_file(self):
        require_original = RequireOriginalVoice(
            original_path=self.original_path,
            output_path=self.output_path,
        )
        require_original.call()

    def _write_replaced_video(self):
        background_format = self._read_background_format()
        builder = BuildReplaceAudioCommand(
            video_path=self.video_path,
            audio_path=self.audio_path,
            output_path=self.output_path,
            background_path=self.background_path,
            background_format=background_format,
            original_path=self.original_path,
        )
        command = builder.call()
        result = run_command(command)
        if result.returncode != 0:
            remove_partial_output(self.output_path)
            message = read_failure_message(
                self.video_path,
                result.stderr,
                prefix="Could not replace the audio in this video",
            )
            raise AudioReplaceFailed(message)

    def _read_background_format(self):
        if self.background_path is None:
            return None
        probe = AudioFormatProbe(audio_path=self.background_path)
        background_format = probe.call()
        return background_format

    def _publish_replaced(self):
        details = {
            "video_path": self.video_path,
            "audio_path": self.audio_path,
            "output_path": self.output_path,
        }
        if self.background_path is not None:
            details["background_path"] = self.background_path
        if self.original_path is not None:
            details["original_path"] = self.original_path
        self.event_bus.publish(EVENT_VIDEO_AUDIO_REPLACED, **details)
