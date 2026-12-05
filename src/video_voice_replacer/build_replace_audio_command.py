from video_voice_replacer.errors import AudioUnreadable
from video_voice_replacer.ffmpeg_runner import read_failure_message, run_command

CHANNEL_LAYOUT_NAMES = {
    "1": "mono",
    "2": "stereo",
}
UNKNOWN_CHANNEL_LAYOUT = "unknown"


class BuildReplaceAudioCommand:
    def __init__(self, *, video_path, audio_path, output_path, background_path=None):
        self.video_path = video_path
        self.audio_path = audio_path
        self.output_path = output_path
        self.background_path = background_path

    def call(self):
        if self.background_path is None:
            return self._build_voice_command()
        return self._build_mix_command()

    def _build_voice_command(self):
        return [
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

    def _build_mix_command(self):
        sample_rate, channel_layout = self._read_background_format()
        voice_format = (
            f"[1:a]aformat=sample_rates={sample_rate}"
            f":channel_layouts={channel_layout}[voice]"
        )
        mix_filter = (
            "[2:a][voice]amix=inputs=2:normalize=0"
            ":duration=first:dropout_transition=0[mixed]"
        )
        filter_graph = voice_format + ";" + mix_filter
        return [
            "ffmpeg",
            "-y",
            "-i",
            self.video_path,
            "-i",
            self.audio_path,
            "-i",
            self.background_path,
            "-filter_complex",
            filter_graph,
            "-map",
            "0:v:0",
            "-map",
            "[mixed]",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            self.output_path,
        ]

    def _read_background_format(self):
        command = [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "stream=sample_rate,channel_layout,channels",
            "-of",
            "default=noprint_wrappers=1",
            self.background_path,
        ]
        result = run_command(command)
        if result.returncode != 0:
            message = read_failure_message(
                self.background_path,
                result.stderr,
                prefix="Could not read this background audio",
            )
            raise AudioUnreadable(message)
        fields = {}
        for line in result.stdout.splitlines():
            if "=" not in line:
                continue
            name, value = line.split("=", 1)
            fields[name] = value
        sample_rate = fields.get("sample_rate", "")
        channel_layout = fields.get("channel_layout", "")
        if channel_layout == "" or channel_layout == UNKNOWN_CHANNEL_LAYOUT:
            channel_count = fields.get("channels", "")
            channel_layout = CHANNEL_LAYOUT_NAMES.get(channel_count, "")
        if sample_rate == "" or channel_layout == "":
            raise AudioUnreadable(
                "Could not read this background audio: "
                f"{self.background_path}"
            )
        return sample_rate, channel_layout
