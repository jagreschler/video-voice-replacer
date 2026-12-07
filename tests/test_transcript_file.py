import pytest

from video_voice_replacer.errors import TranscriptUnreadable
from video_voice_replacer.transcript_file import read_transcript


def test_read_transcript_returns_each_segment(tmp_path):
    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text(
        '[\n  {"start": 2.4, "end": 5.1, "text": "café"}\n]\n',
        encoding="utf-8",
    )

    segments = read_transcript(transcript_path)

    assert len(segments) == 1
    segment = segments[0]
    assert segment.start == 2.4
    assert segment.end == 5.1
    assert segment.text == "café"


def test_read_transcript_rejects_a_missing_file(tmp_path):
    transcript_path = tmp_path / "missing.json"

    with pytest.raises(TranscriptUnreadable, match="does not exist"):
        read_transcript(transcript_path)


def test_read_transcript_rejects_invalid_json(tmp_path):
    transcript_path = tmp_path / "broken.json"
    transcript_path.write_text("{not json", encoding="utf-8")

    with pytest.raises(TranscriptUnreadable, match="Could not read"):
        read_transcript(transcript_path)


def test_read_transcript_rejects_a_file_that_is_not_a_segment_list(tmp_path):
    transcript_path = tmp_path / "notes.json"
    transcript_path.write_text('{"start": 1, "end": 2, "text": "hello"}', encoding="utf-8")

    with pytest.raises(TranscriptUnreadable, match="Could not read"):
        read_transcript(transcript_path)


def test_read_transcript_rejects_a_segment_missing_text(tmp_path):
    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text('[{"start": 0, "end": 1}]', encoding="utf-8")

    with pytest.raises(TranscriptUnreadable, match="Could not read"):
        read_transcript(transcript_path)
