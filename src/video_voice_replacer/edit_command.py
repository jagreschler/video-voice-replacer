import sys

from video_voice_replacer.errors import TranscriptUnreadable
from video_voice_replacer.events import EventBus
from video_voice_replacer.transcript_file import read_transcript


def run_edit(parsed):
    event_bus = EventBus()
    try:
        segments = read_transcript(parsed.transcript_path)
    except TranscriptUnreadable as error:
        print(error, file=sys.stderr)
        return 1
    from video_voice_replacer.transcript_editor import TranscriptEditor

    editor = TranscriptEditor(
        segments=segments,
        output_path=parsed.transcript_path,
        event_bus=event_bus,
    )
    editor.show()
    return 0
