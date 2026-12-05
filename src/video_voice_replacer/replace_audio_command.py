import sys

from video_voice_replacer.errors import (
    AudioReplaceFailed,
    AudioUnreadable,
    MissingFfmpeg,
    OutputMatchesInput,
    VideoUnreadable,
)
from video_voice_replacer.events import EventBus
from video_voice_replacer.replace_video_audio import ReplaceVideoAudio


def run_replace_audio(parsed):
    event_bus = EventBus()
    command = ReplaceVideoAudio(
        video_path=parsed.video_path,
        audio_path=parsed.audio_path,
        output_path=parsed.output_path,
        background_path=parsed.background_path,
        event_bus=event_bus,
    )
    try:
        command.call()
    except (
        MissingFfmpeg,
        OutputMatchesInput,
        VideoUnreadable,
        AudioUnreadable,
        AudioReplaceFailed,
    ) as error:
        print(error, file=sys.stderr)
        return 1
    return 0
