ORIGINAL_VOICE_VOLUME = 0.5


class BuildOriginalVoiceMix:
    def __init__(
        self,
        *,
        video_path,
        audio_path,
        output_path,
        original_path,
        background_path=None,
        background_format=None,
    ):
        self.video_path = video_path
        self.audio_path = audio_path
        self.output_path = output_path
        self.original_path = original_path
        self.background_path = background_path
        self.background_format = background_format

    def call(self):
        if self.background_path is None:
            return self._build_original_mix_command()
        return self._build_background_and_original_command()

    def _build_original_mix_command(self):
        filter_graph = (
            f"[2:a]volume={ORIGINAL_VOICE_VOLUME}[original];"
            "[1:a][original]amix=inputs=2:normalize=0"
            ":duration=longest:dropout_transition=0[mixed]"
        )
        return [
            "ffmpeg",
            "-y",
            "-i",
            self.video_path,
            "-i",
            self.audio_path,
            "-i",
            self.original_path,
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

    def _build_background_and_original_command(self):
        sample_rate = self.background_format.sample_rate
        channel_layout = self.background_format.channel_layout
        voice_format = (
            f"[1:a]aformat=sample_rates={sample_rate}"
            f":channel_layouts={channel_layout}[voice]"
        )
        original_format = (
            f"[3:a]volume={ORIGINAL_VOICE_VOLUME},"
            f"aformat=sample_rates={sample_rate}"
            f":channel_layouts={channel_layout}[original]"
        )
        mix_filter = (
            "[2:a][voice][original]amix=inputs=3:normalize=0"
            ":duration=first:dropout_transition=0[mixed]"
        )
        filter_graph = voice_format + ";" + original_format + ";" + mix_filter
        return [
            "ffmpeg",
            "-y",
            "-i",
            self.video_path,
            "-i",
            self.audio_path,
            "-i",
            self.background_path,
            "-i",
            self.original_path,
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
