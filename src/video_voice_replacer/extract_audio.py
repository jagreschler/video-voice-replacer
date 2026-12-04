import subprocess
from pathlib import Path

from video_voice_replacer.errors import MissingFfmpeg, NoAudioTrack, VideoUnreadable
from video_voice_replacer.events import EVENT_AUDIO_EXTRACTED, shared_event_bus

MISSING_FFMPEG_MESSAGE = "ffmpeg is not installed. Install ffmpeg and try again."


class ExtractAudio:
    def __init__(self, *, video_path, output_path, event_bus=None):
        self.video_path = str(video_path)
        self.output_path = str(output_path)
        if event_bus is None:
            event_bus = shared_event_bus
        self.event_bus = event_bus

    def call(self):
        self._require_audio_track()
        self._write_wav()
        self.event_bus.publish(
            EVENT_AUDIO_EXTRACTED,
            video_path=self.video_path,
            output_path=self.output_path,
        )

    def _require_audio_track(self):
        command = [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "a",
            "-show_entries",
            "stream=index",
            "-of",
            "csv=p=0",
            self.video_path,
        ]
        result = _run_command(command)
        if result.returncode != 0:
            message = _read_failure_message(self.video_path, result.stderr)
            raise VideoUnreadable(message)
        audio_indexes = result.stdout.strip()
        if audio_indexes == "":
            raise NoAudioTrack(f"This video has no audio track: {self.video_path}")

    def _write_wav(self):
        command = [
            "ffmpeg",
            "-y",
            "-i",
            self.video_path,
            "-vn",
            "-acodec",
            "pcm_s16le",
            self.output_path,
        ]
        result = _run_command(command)
        if result.returncode != 0:
            _remove_partial_output(self.output_path)
            message = _read_failure_message(self.video_path, result.stderr)
            raise VideoUnreadable(message)


def _run_command(command):
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as error:
        raise MissingFfmpeg(MISSING_FFMPEG_MESSAGE) from error
    return result


def _read_failure_message(video_path, stderr):
    stderr_text = stderr.strip()
    lines = stderr_text.splitlines()
    if len(lines) == 0:
        return f"Could not read this video: {video_path}"
    detail = lines[-1]
    return f"Could not read this video: {video_path} ({detail})"


def _remove_partial_output(output_path):
    path = Path(output_path)
    if path.is_file():
        path.unlink()
