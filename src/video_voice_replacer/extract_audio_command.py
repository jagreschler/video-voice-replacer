import sys

from video_voice_replacer.errors import MissingFfmpeg, NoAudioTrack, VideoUnreadable
from video_voice_replacer.events import EventBus
from video_voice_replacer.extract_audio import ExtractAudio


def run_extract_audio(parsed):
    event_bus = EventBus()
    command = ExtractAudio(
        video_path=parsed.video_path,
        output_path=parsed.output_path,
        event_bus=event_bus,
    )
    try:
        command.call()
    except (MissingFfmpeg, NoAudioTrack, VideoUnreadable) as error:
        print(error, file=sys.stderr)
        return 1
    return 0
