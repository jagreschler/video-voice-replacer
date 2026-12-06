from pathlib import Path

from video_voice_replacer.audio_format_probe import AudioFormatProbe
from video_voice_replacer.build_replace_audio_command import BuildReplaceAudioCommand
from video_voice_replacer.errors import (
    AudioReplaceFailed,
    AudioUnreadable,
    VideoUnreadable,
)
from video_voice_replacer.events import EVENT_VIDEO_AUDIO_REPLACED
from video_voice_replacer.ffmpeg_runner import (
    read_failure_message,
    remove_partial_output,
    run_command,
)
from video_voice_replacer.match_voice_loudness import MatchVoiceLoudness
from video_voice_replacer.require_distinct_output import RequireDistinctOutput
from video_voice_replacer.require_original_voice import RequireOriginalVoice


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
        loudness_reference_path=None,
        match_loudness=True,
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
        self.loudness_reference_path = None
        if loudness_reference_path is not None:
            self.loudness_reference_path = str(loudness_reference_path)
        self.match_loudness = match_loudness

    def call(self):
        self._require_output_differs_from_inputs()
        self._require_video_file()
        self._require_audio_file()
        self._require_background_file()
        command = RequireOriginalVoice(original_path=self.original_path)
        command.call()
        loudness_match = self._loudness_match()
        voice_path = self.audio_path
        if loudness_match is not None:
            voice_path = loudness_match.matched_path
        try:
            self._write_replaced_video(voice_path)
        finally:
            if loudness_match is not None:
                loudness_match.cleanup()
        if loudness_match is not None:
            loudness_match.publish()
        self._publish_replaced()

    def _loudness_match(self):
        if not self.match_loudness:
            return None
        command = MatchVoiceLoudness(
            video_path=self.video_path,
            voice_path=self.audio_path,
            original_path=self.original_path,
            loudness_reference_path=self.loudness_reference_path,
            event_bus=self.event_bus,
        )
        command.call()
        return command

    def _require_output_differs_from_inputs(self):
        command = RequireDistinctOutput(
            output_path=self.output_path,
            video_path=self.video_path,
            audio_path=self.audio_path,
            background_path=self.background_path,
            original_path=self.original_path,
        )
        command.call()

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

    def _write_replaced_video(self, voice_path):
        background_format = None
        if self.background_path is not None:
            probe = AudioFormatProbe(audio_path=self.background_path)
            background_format = probe.call()
        builder = BuildReplaceAudioCommand(
            video_path=self.video_path,
            audio_path=voice_path,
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
