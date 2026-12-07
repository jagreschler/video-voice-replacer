from video_voice_replacer.audio_format_probe import AudioFormatProbe
from video_voice_replacer.build_replace_audio_command import BuildReplaceAudioCommand
from video_voice_replacer.errors import AudioReplaceFailed
from video_voice_replacer.events import EVENT_VIDEO_AUDIO_REPLACED
from video_voice_replacer.ffmpeg_runner import (
    read_failure_message,
    remove_partial_output,
    run_command,
)
from video_voice_replacer.match_voice_loudness import MatchVoiceLoudness
from video_voice_replacer.require_replace_inputs import RequireReplaceInputs
from video_voice_replacer.unchanged_voice_loudness import UnchangedVoiceLoudness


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
        self.background_path = _optional_path(background_path)
        self.original_path = _optional_path(original_path)
        self.loudness_reference_path = _optional_path(loudness_reference_path)
        self.match_loudness = match_loudness

    def call(self):
        self._require_inputs()
        loudness_match = self._loudness_match()
        try:
            self._write_replaced_video(loudness_match.matched_path)
        finally:
            loudness_match.cleanup()
        loudness_match.publish()
        self._publish_replaced()

    def _require_inputs(self):
        command = RequireReplaceInputs(
            video_path=self.video_path,
            audio_path=self.audio_path,
            output_path=self.output_path,
            background_path=self.background_path,
            original_path=self.original_path,
            loudness_reference_path=self.loudness_reference_path,
        )
        command.call()

    def _loudness_match(self):
        command = self._loudness_command()
        command.call()
        return command

    def _loudness_command(self):
        if not self.match_loudness:
            return UnchangedVoiceLoudness(voice_path=self.audio_path)
        return MatchVoiceLoudness(
            video_path=self.video_path,
            voice_path=self.audio_path,
            original_path=self.original_path,
            loudness_reference_path=self.loudness_reference_path,
            event_bus=self.event_bus,
        )

    def _write_replaced_video(self, voice_path):
        builder = BuildReplaceAudioCommand(
            video_path=self.video_path,
            audio_path=voice_path,
            output_path=self.output_path,
            background_path=self.background_path,
            background_format=self._background_format(),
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

    def _background_format(self):
        if self.background_path is None:
            return None
        probe = AudioFormatProbe(audio_path=self.background_path)
        return probe.call()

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


def _optional_path(path):
    if path is None:
        return None
    return str(path)
