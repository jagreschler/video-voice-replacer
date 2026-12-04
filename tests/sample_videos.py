import subprocess


def run_ffmpeg(arguments):
    command = ["ffmpeg", "-y", *arguments]
    completed = subprocess.run(command, capture_output=True, text=True)
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr)
    return completed
