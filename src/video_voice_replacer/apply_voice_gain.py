from video_voice_replacer.errors import AudioReplaceFailed
from video_voice_replacer.ffmpeg_runner import (
    read_failure_message,
    remove_partial_output,
    run_command,
)


class ApplyVoiceGain:
    def __init__(self, *, audio_path, output_path, gain_db):
        self.audio_path = str(audio_path)
        self.output_path = str(output_path)
        self.gain_db = gain_db

    def call(self):
        result = run_command(self._command())
        if result.returncode != 0:
            remove_partial_output(self.output_path)
            message = read_failure_message(
                self.audio_path,
                result.stderr,
                prefix="Could not match the voice loudness",
            )
            raise AudioReplaceFailed(message)

    def _command(self):
        return [
            "ffmpeg",
            "-y",
            "-i",
            self.audio_path,
            "-af",
            f"volume={self.gain_db:.1f}dB",
            "-c:a",
            "pcm_s16le",
            self.output_path,
        ]
