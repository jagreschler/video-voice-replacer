from pathlib import Path

from video_voice_replacer.errors import (
    AudioReplaceFailed,
    AudioUnreadable,
    OutputMatchesInput,
    VideoUnreadable,
)
from video_voice_replacer.events import EVENT_VIDEO_AUDIO_REPLACED
from video_voice_replacer.extract_audio import run_command


class ReplaceVideoAudio:
    def __init__(self, *, video_path, audio_path, output_path, event_bus):
        self.video_path = str(video_path)
        self.audio_path = str(audio_path)
        self.output_path = str(output_path)
        self.event_bus = event_bus

    def call(self):
        self._require_separate_output()
        self._require_video_file()
        self._require_audio_file()
        self._write_replaced_video()
        self.event_bus.publish(
            EVENT_VIDEO_AUDIO_REPLACED,
            video_path=self.video_path,
            audio_path=self.audio_path,
            output_path=self.output_path,
        )

    def _require_separate_output(self):
        video_file = Path(self.video_path)
        output_file = Path(self.output_path)
        same_path = video_file.resolve() == output_file.resolve()
        both_exist = video_file.exists() and output_file.exists()
        same_file = both_exist and video_file.samefile(output_file)
        if same_path or same_file:
            raise OutputMatchesInput(
                "The output path is the same as the input video: "
                f"{self.video_path}"
            )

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

    def _write_replaced_video(self):
        command = [
            "ffmpeg",
            "-y",
            "-i",
            self.video_path,
            "-i",
            self.audio_path,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            self.output_path,
        ]
        result = run_command(command)
        if result.returncode != 0:
            _remove_partial_output(self.output_path)
            message = _read_failure_message(self.video_path, result.stderr)
            raise AudioReplaceFailed(message)


def _read_failure_message(video_path, stderr):
    stderr_text = stderr.strip()
    lines = stderr_text.splitlines()
    if len(lines) == 0:
        return f"Could not replace the audio in this video: {video_path}"
    detail = lines[-1]
    return f"Could not replace the audio in this video: {video_path} ({detail})"


def _remove_partial_output(output_path):
    path = Path(output_path)
    if path.is_file():
        path.unlink()
