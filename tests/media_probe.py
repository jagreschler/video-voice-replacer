import subprocess


def measure_duration(path):
    command = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=True)
    duration_text = completed.stdout.strip()
    return float(duration_text)


def audio_stream_exists(path):
    command = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "a",
        "-show_entries",
        "stream=codec_type",
        "-of",
        "csv=p=0",
        str(path),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=True)
    stream_names = completed.stdout.strip()
    return stream_names != ""


def count_streams(path, selector):
    text = _probe_stream_csv(path, selector, "stream=index")
    if text == "":
        return 0
    return len(text.splitlines())


def stream_codec_name(path, selector):
    text = _probe_stream_csv(path, selector, "stream=codec_name")
    lines = text.splitlines()
    if len(lines) == 0:
        raise RuntimeError(f"No {selector} stream in {path}")
    return lines[0]


def stream_duration(path, selector):
    text = _probe_stream_csv(path, selector, "stream=duration")
    lines = text.splitlines()
    if len(lines) == 0:
        raise RuntimeError(f"No {selector} stream in {path}")
    return float(lines[0])


def _probe_stream_csv(path, selector, entries):
    command = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        selector,
        "-show_entries",
        entries,
        "-of",
        "csv=p=0",
        str(path),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=True)
    return completed.stdout.strip()
