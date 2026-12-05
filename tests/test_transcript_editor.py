import json

import pytest

from video_voice_replacer.events import EVENT_TRANSCRIPT_SAVED, EventBus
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
        text_field.focus_force()
        root.update()
        text_field.event_generate("<KeyRelease>")
        assert editor.status_label.cget("text") == ""
    finally:
        root.destroy()


def test_save_button_reports_a_missing_directory(tmp_path):
    tkinter = pytest.importorskip("tkinter")
    try:
        root = tkinter.Tk()
    except tkinter.TclError:
        pytest.skip("No display available")

    try:
        output_path = tmp_path / "missing" / "transcript.json"
        segments = [TranscriptSegment(start=2.4, end=5.1, text="hello")]
        received_events = []
        event_bus = EventBus()
        event_bus.subscribe(EVENT_TRANSCRIPT_SAVED, received_events.append)
        editor = TranscriptEditor(
            segments=segments,
            output_path=output_path,
            event_bus=event_bus,
            root=root,
        )
        editor.save_button.invoke()
        status_text = editor.status_label.cget("text")
        assert status_text.startswith("Could not save:")
        assert str(output_path) in status_text
        assert received_events == []
        assert not output_path.exists()
    finally:
        root.destroy()
