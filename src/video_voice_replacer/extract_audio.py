from video_voice_replacer.errors import NoAudioTrack, VideoUnreadable
from video_voice_replacer.events import EVENT_AUDIO_EXTRACTED
from video_voice_replacer.ffmpeg_runner import (
    read_failure_message,
    remove_partial_output,
    run_command,
)


class ExtractAudio:
    def __init__(self, *, video_path, output_path, event_bus):
        self.video_path = str(video_path)
        self.output_path = str(output_path)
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
        result = run_command(command)
        if result.returncode != 0:
            message = read_failure_message(
                self.video_path,
                result.stderr,
                prefix="Could not read this video",
            )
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
        result = run_command(command)
        if result.returncode != 0:
            remove_partial_output(self.output_path)
            message = read_failure_message(
                self.video_path,
                result.stderr,
                prefix="Could not read this video",
            )
            raise VideoUnreadable(message)
