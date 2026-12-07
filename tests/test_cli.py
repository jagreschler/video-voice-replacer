import subprocess
import sys


def test_extract_and_transcribe_do_not_import_tkinter(tmp_path):
    video_path = tmp_path / "missing.mp4"
    audio_path = tmp_path / "missing.wav"
    output_path = tmp_path / "out"
    script = """
import sys
from video_voice_replacer.cli import main
main(["extract-audio", sys.argv[1], sys.argv[3]])
main(["transcribe", sys.argv[2], sys.argv[3]])
main(["replace-audio", sys.argv[1], sys.argv[2], "-o", sys.argv[3]])
if "tkinter" in sys.modules:
    raise SystemExit("tkinter was imported")
"""

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            script,
            str(video_path),
            str(audio_path),
            str(output_path),
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
