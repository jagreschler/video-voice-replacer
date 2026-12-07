from video_voice_replacer.ffmpeg_runner import (
    read_failure_message,
    remove_partial_output,
)


def test_read_failure_message_uses_the_prefix_and_the_last_line():
    stderr = "banner\nError opening input files: Invalid data"

    message = read_failure_message(
        "clip.mp4",
        stderr,
        prefix="Could not read this video",
    )

    assert message == (
        "Could not read this video: clip.mp4 "
        "(Error opening input files: Invalid data)"
    )


def test_read_failure_message_uses_the_prefix_when_stderr_is_empty():
    message = read_failure_message(
        "clip.mp4",
        "  \n",
        prefix="Could not replace the audio in this video",
    )

    assert message == "Could not replace the audio in this video: clip.mp4"


def test_remove_partial_output_deletes_a_file(tmp_path):
    output_path = tmp_path / "partial.mp4"
    output_path.write_bytes(b"partial")

    remove_partial_output(output_path)

    assert not output_path.exists()


def test_remove_partial_output_leaves_a_missing_path_alone(tmp_path):
    output_path = tmp_path / "missing.mp4"

    remove_partial_output(output_path)

    assert not output_path.exists()
