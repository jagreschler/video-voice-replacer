from video_voice_replacer.build_original_voice_mix import BuildOriginalVoiceMix


class BuildReplaceAudioCommand:
    def __init__(
        self,
        *,
        video_path,
        audio_path,
        output_path,
        background_path=None,
        background_format=None,
        original_path=None,
    ):
        self.video_path = video_path
        self.audio_path = audio_path
        self.output_path = output_path
        self.background_path = background_path
        self.background_format = background_format
        self.original_path = original_path

    def call(self):
        if self.original_path is None and self.background_path is None:
            return self._build_voice_command()
        if self.original_path is None:
            return self._build_mix_command()
        mix = BuildOriginalVoiceMix(
            video_path=self.video_path,
            audio_path=self.audio_path,
            output_path=self.output_path,
            original_path=self.original_path,
            background_path=self.background_path,
            background_format=self.background_format,
        )
        return mix.call()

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
        sample_rate = self.background_format.sample_rate
        channel_layout = self.background_format.channel_layout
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
