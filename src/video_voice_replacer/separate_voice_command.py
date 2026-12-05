import sys

from video_voice_replacer.errors import (
    AudioUnreadable,
    MissingFfmpeg,
    OutputMatchesInput,
    VoiceSeparationFailed,
)
from video_voice_replacer.events import EventBus
from video_voice_replacer.separate_voice import SeparateVoice


def run_separate_voice(parsed):
    from video_voice_replacer.voice_separator import VoiceSeparator

    event_bus = EventBus()
    separator = VoiceSeparator()
    command = SeparateVoice(
        audio_path=parsed.audio_path,
        voice_path=parsed.voice_path,
        background_path=parsed.background_path,
        event_bus=event_bus,
        separator=separator,
    )
    try:
        command.call()
    except (
        AudioUnreadable,
        MissingFfmpeg,
        OutputMatchesInput,
        VoiceSeparationFailed,
    ) as error:
        print(error, file=sys.stderr)
        return 1
    return 0
