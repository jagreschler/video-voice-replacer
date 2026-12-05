import json

import pytest

from video_voice_replacer.events import EventBus
from video_voice_replacer.transcript_editor import TranscriptEditor
from video_voice_replacer.transcript_segment import TranscriptSegment


def test_save_button_writes_the_edited_text(tmp_path):
    tkinter = pytest.importorskip("tkinter")
    try:
        root = tkinter.Tk()
    except tkinter.TclError:
        pytest.skip("No display available")

    try:
        transcript_path = tmp_path / "transcript.json"
        segments = [
            TranscriptSegment(start=2.4, end=5.1, text="hello"),
            TranscriptSegment(start=6.0, end=7.5, text="there"),
        ]
        event_bus = EventBus()
        editor = TranscriptEditor(
            segments=segments,
            output_path=transcript_path,
            event_bus=event_bus,
            root=root,
        )
        time_label = editor.time_labels[0]
        assert time_label.cget("text") == "0:02.4 to 0:05.1"
        text_field = editor.text_fields[0]
        text_field.delete(0, tkinter.END)
        text_field.insert(0, "café")
        editor.save_button.invoke()
        transcript_text = transcript_path.read_text(encoding="utf-8")
        records = json.loads(transcript_text)
        assert records[0]["text"] == "café"
        assert records[0]["start"] == 2.4
        assert records[0]["end"] == 5.1
        assert records[1]["text"] == "there"
        assert records[1]["start"] == 6.0
        assert records[1]["end"] == 7.5
        assert editor.status_label.cget("text") == "Saved"
    finally:
        root.destroy()
