import tempfile
from pathlib import Path

from video_voice_replacer.clip_tempo import (
    atempo_chain,
    factor_is_limited,
    length_is_close,
    speed_factor,
)
from video_voice_replacer.errors import MissingFfmpeg, SpeechFailed
from video_voice_replacer.ffmpeg_runner import (
    read_failure_message,
    remove_partial_output,
    run_command,
)
from video_voice_replacer.wav_file import encode_wav, read_wav_clip

PCM_CODECS = {
    1: "pcm_u8",
    2: "pcm_s16le",
    3: "pcm_s24le",
    4: "pcm_s32le",
}


class FitClipToLength:
    def __init__(self, *, clip, target_seconds):
        self.clip = clip
        self.target_seconds = target_seconds
        self.fitted = False
        self.hit_speed_limit = False

    def call(self):
        if self.clip.frame_count == 0:
            return self.clip
        source_seconds = self.clip.frame_count / self.clip.sample_rate
        if length_is_close(source_seconds, self.target_seconds):
            return self.clip
        factor = speed_factor(source_seconds, self.target_seconds)
        self.fitted = True
        self.hit_speed_limit = factor_is_limited(source_seconds, self.target_seconds)
        filters = atempo_chain(factor)
        wav_bytes = _stretched_wav(self.clip, filters)
        fitted_clip = read_wav_clip(wav_bytes)
        return fitted_clip


def _stretched_wav(clip, filters):
    codec = PCM_CODECS.get(clip.sample_width)
    if codec is None:
        width = clip.sample_width
        message = (
            "Could not fit this spoken line: "
            f"unsupported sample width {width} bytes."
        )
        raise SpeechFailed(message)
    source_bytes = encode_wav(
        frames=clip.frames,
        channel_count=clip.channel_count,
        sample_width=clip.sample_width,
        sample_rate=clip.sample_rate,
    )
    graph = _filter_graph(filters)
    try:
        fitted_bytes = _run_atempo(
            source_bytes=source_bytes,
            graph=graph,
            codec=codec,
            channel_count=clip.channel_count,
            sample_rate=clip.sample_rate,
        )
    except MissingFfmpeg as error:
        raise SpeechFailed(str(error)) from error
    return fitted_bytes


def _filter_graph(filters):
    parts = []
    for value in filters:
        part = f"atempo={value:.8f}"
        parts.append(part)
    graph = ",".join(parts)
    return graph


def _run_atempo(*, source_bytes, graph, codec, channel_count, sample_rate):
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        source_path = folder / "source.wav"
        fitted_path = folder / "fitted.wav"
        source_path.write_bytes(source_bytes)
        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(source_path),
            "-filter:a",
            graph,
            "-ac",
            str(channel_count),
            "-ar",
            str(sample_rate),
            "-acodec",
            codec,
            str(fitted_path),
        ]
        result = run_command(command)
        if result.returncode != 0:
            remove_partial_output(fitted_path)
            message = read_failure_message(
                str(source_path),
                result.stderr,
                prefix="Could not fit this spoken line",
            )
            raise SpeechFailed(message)
        fitted_bytes = fitted_path.read_bytes()
    return fitted_bytes
