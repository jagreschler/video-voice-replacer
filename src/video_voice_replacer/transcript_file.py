import json
from pathlib import Path

from video_voice_replacer.errors import TranscriptUnreadable
from video_voice_replacer.transcript_segment import TranscriptSegment


def read_transcript(transcript_path):
    path = Path(transcript_path)
    if not path.exists():
        raise TranscriptUnreadable(
            f"This transcript file does not exist: {transcript_path}"
        )
    transcript_text = _read_text(path, transcript_path)
    records = _read_records(transcript_text, transcript_path)
    segments = _segments_from_records(records, transcript_path)
    return segments


def write_transcript(output_path, segments):
    records = []
    for segment in segments:
        record = {
            "start": segment.start,
            "end": segment.end,
            "text": segment.text,
        }
        records.append(record)
    transcript_text = json.dumps(records, indent=2, ensure_ascii=False)
    transcript_text = transcript_text + "\n"
    output_file = Path(output_path)
    output_file.write_text(transcript_text, encoding="utf-8")


def _read_text(path, transcript_path):
    try:
        transcript_text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise TranscriptUnreadable(
            f"Could not read this transcript: {transcript_path}"
        ) from error
    return transcript_text


def _read_records(transcript_text, transcript_path):
    try:
        records = json.loads(transcript_text)
    except json.JSONDecodeError as error:
        raise TranscriptUnreadable(
            f"Could not read this transcript: {transcript_path}"
        ) from error
    if not isinstance(records, list):
        raise TranscriptUnreadable(
            f"Could not read this transcript: {transcript_path}"
        )
    return records


def _segments_from_records(records, transcript_path):
    segments = []
    for record in records:
        segment = _segment_from_record(record, transcript_path)
        segments.append(segment)
    return segments


def _segment_from_record(record, transcript_path):
    if not isinstance(record, dict):
        raise TranscriptUnreadable(
            f"Could not read this transcript: {transcript_path}"
        )
    start = record.get("start")
    end = record.get("end")
    text = record.get("text")
    if not _is_number(start) or not _is_number(end) or not isinstance(text, str):
        raise TranscriptUnreadable(
            f"Could not read this transcript: {transcript_path}"
        )
    segment = TranscriptSegment(start=start, end=end, text=text)
    return segment


def _is_number(value):
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    if isinstance(value, float):
        return True
    return False
