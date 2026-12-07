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


def video_stream_md5(path):
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-c",
        "copy",
        "-f",
        "md5",
        "-",
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=True)
    return completed.stdout.strip()


def measure_band_rms(path, frequency, seconds):
    low_frequency = frequency - 50
    high_frequency = frequency + 50
    audio_filter = (
        f"highpass=f={low_frequency},lowpass=f={high_frequency},"
        "astats=metadata=1:reset=0,"
        "ametadata=print:key=lavfi.astats.Overall.RMS_level"
    )
    command = [
        "ffmpeg",
        "-hide_banner",
        "-i",
        str(path),
        "-t",
        str(seconds),
        "-af",
        audio_filter,
        "-f",
        "null",
        "-",
    ]
    completed = subprocess.run(command, capture_output=True, text=True)
    measured = None
    for line in completed.stderr.splitlines():
        if "RMS_level=" not in line:
            continue
        value_text = line.split("RMS_level=", 1)[1]
        measured = float(value_text.strip())
    if measured is None:
        raise RuntimeError(completed.stderr)
    return measured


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
