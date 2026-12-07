import json
import math

from video_voice_replacer.ffmpeg_runner import run_command

SILENT_LUFS = -70.0


class MeasureIntegratedLoudness:
    def __init__(self, *, audio_path):
        self.audio_path = str(audio_path)

    def call(self):
        result = run_command(self._command())
        if result.returncode != 0:
            return None
        return read_integrated_loudness(result.stderr)

    def _command(self):
        return [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            self.audio_path,
            "-af",
            "loudnorm=print_format=json",
            "-f",
            "null",
            "-",
        ]


def read_integrated_loudness(stderr):
    payload = _loudnorm_payload(stderr)
    if payload is None:
        return None
    raw_loudness = payload.get("input_i")
    try:
        loudness = float(raw_loudness)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(loudness):
        return None
    if loudness <= SILENT_LUFS:
        return None
    return loudness


def _loudnorm_payload(stderr):
    start = stderr.rfind("{")
    end = stderr.rfind("}")
    if start < 0 or end < start:
        return None
    try:
        payload = json.loads(stderr[start:end + 1])
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict):
        return None
    return payload
