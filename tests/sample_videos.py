import subprocess


def run_ffmpeg(arguments):
    command = ["ffmpeg", "-y", *arguments]
    completed = subprocess.run(command, capture_output=True, text=True)
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr)
    return completed


def write_tone(
    path,
    frequency,
    seconds,
    sample_rate=16000,
    channel_count=1,
    codec="pcm_s16le",
    volume=None,
):
    arguments = [
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency={frequency}:sample_rate={sample_rate}",
        "-t",
        str(seconds),
        "-ac",
        str(channel_count),
    ]
    if volume is not None:
        arguments.extend(["-af", f"volume={volume}"])
    arguments.extend(["-c:a", codec, str(path)])
    run_ffmpeg(arguments)
