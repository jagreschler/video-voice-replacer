from video_voice_replacer.audio_format import AudioFormat
from video_voice_replacer.errors import AudioUnreadable
from video_voice_replacer.ffmpeg_runner import read_failure_message, run_command

CHANNEL_LAYOUT_NAMES = {
    "1": "mono",
    "2": "stereo",
}
UNKNOWN_CHANNEL_LAYOUT = "unknown"


class AudioFormatProbe:
    def __init__(self, *, audio_path):
        self.audio_path = str(audio_path)

    def call(self):
        fields = self._read_fields()
        sample_rate = fields.get("sample_rate", "")
        channel_layout = self._resolve_channel_layout(fields)
        if sample_rate == "" or channel_layout == "":
            raise AudioUnreadable(
                "Could not read this background audio: "
                f"{self.audio_path}"
            )
        background_format = AudioFormat(
            sample_rate=sample_rate,
            channel_layout=channel_layout,
        )
        return background_format

    def _read_fields(self):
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
            self.audio_path,
        ]
        result = run_command(command)
        if result.returncode != 0:
            message = read_failure_message(
                self.audio_path,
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
        return fields

    def _resolve_channel_layout(self, fields):
        channel_layout = fields.get("channel_layout", "")
        if channel_layout != "" and channel_layout != UNKNOWN_CHANNEL_LAYOUT:
            return channel_layout
        channel_count = fields.get("channels", "")
        named_layout = CHANNEL_LAYOUT_NAMES.get(channel_count, "")
        if named_layout != "":
            return named_layout
        if channel_count.isdigit() and int(channel_count) > 2:
            raise AudioUnreadable(
                "Only mono or stereo backgrounds are supported: "
                f"{self.audio_path}"
            )
        return ""
