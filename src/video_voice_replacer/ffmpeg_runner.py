import subprocess
from pathlib import Path

from video_voice_replacer.errors import MissingFfmpeg

MISSING_FFMPEG_MESSAGE = "ffmpeg is not installed. Install ffmpeg and try again."


def run_command(command):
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


def read_failure_message(path, stderr, *, prefix):
    stderr_text = stderr.strip()
    lines = stderr_text.splitlines()
    if len(lines) == 0:
        return f"{prefix}: {path}"
    detail = lines[-1]
    return f"{prefix}: {path} ({detail})"


def remove_partial_output(output_path):
    path = Path(output_path)
    if path.is_file():
        path.unlink()
