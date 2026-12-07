import json

from video_voice_replacer.events import EVENT_TRANSCRIPT_SAVED, EventBus
from video_voice_replacer.save_transcript import SaveTranscript
from video_voice_replacer.transcript_file import read_transcript
from video_voice_replacer.transcript_segment import TranscriptSegment


def test_call_keeps_times_and_writes_edited_text(tmp_path):
    output_path = tmp_path / "transcript.json"
    segments = [
        TranscriptSegment(start=2.4, end=5.1, text="café"),
        TranscriptSegment(start=8.0, end=9.25, text="later words"),
        TranscriptSegment(start=1.0, end=2.0, text="kept earlier"),
    ]
    received_events = []
    event_bus = EventBus()

    def remember(details):
        assert output_path.is_file()
        received_events.append(details)

    event_bus.subscribe(EVENT_TRANSCRIPT_SAVED, remember)
    command = SaveTranscript(
        output_path=output_path,
        segments=segments,
        event_bus=event_bus,
    )

    command.call()

    transcript_text = output_path.read_text(encoding="utf-8")
    records = json.loads(transcript_text)
    loaded = read_transcript(output_path)
    assert "café" in transcript_text
    assert len(records) == len(segments)
    assert len(loaded) == len(segments)
    for segment, record, loaded_segment in zip(segments, records, loaded):
        assert record["start"] == segment.start
        assert record["end"] == segment.end
        assert record["text"] == segment.text
        assert loaded_segment.start == segment.start
        assert loaded_segment.end == segment.end
        assert loaded_segment.text == segment.text
    assert len(received_events) == 1
    event_details = received_events[0]
    assert event_details["output_path"] == str(output_path)


def test_call_writes_an_empty_list(tmp_path):
    output_path = tmp_path / "transcript.json"
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_TRANSCRIPT_SAVED, received_events.append)
    command = SaveTranscript(
        output_path=output_path,
        segments=[],
        event_bus=event_bus,
    )

    command.call()

    transcript_text = output_path.read_text(encoding="utf-8")
    records = json.loads(transcript_text)
    assert records == []
    assert len(received_events) == 1
