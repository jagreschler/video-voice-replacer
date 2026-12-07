import sys

from video_voice_replacer.errors import (
    AudioReplaceFailed,
    AudioUnreadable,
    MissingFfmpeg,
    OutputMatchesInput,
    VideoUnreadable,
)
from video_voice_replacer.events import (
    EVENT_LOUDNESS_MATCHED,
    EVENT_LOUDNESS_MATCH_SKIPPED,
    EVENT_VIDEO_AUDIO_REPLACED,
    EventBus,
)
from video_voice_replacer.replace_video_audio import ReplaceVideoAudio

ORIGINAL_MIXED_IN = "Original voice mixed in for checking sync."
LOUDNESS_UNCHANGED = (
    "Could not measure loudness, so the new voice level is unchanged."
)


def run_replace_audio(parsed):
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VIDEO_AUDIO_REPLACED, print_original_mix)
    event_bus.subscribe(EVENT_LOUDNESS_MATCHED, print_loudness_match)
    event_bus.subscribe(EVENT_LOUDNESS_MATCH_SKIPPED, print_loudness_skipped)
    command = ReplaceVideoAudio(
        video_path=parsed.video_path,
        audio_path=parsed.audio_path,
        output_path=parsed.output_path,
        background_path=parsed.background_path,
        original_path=parsed.original_path,
        loudness_reference_path=parsed.loudness_reference_path,
        event_bus=event_bus,
        match_loudness=not parsed.no_match_loudness,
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


def print_original_mix(details):
    if "original_path" not in details:
        return
    print(ORIGINAL_MIXED_IN)


def print_loudness_match(details):
    gain_db = details["gain_db"]
    print(f"Matched voice loudness ({gain_db:+.1f} dB).")


def print_loudness_skipped(details):
    print(LOUDNESS_UNCHANGED)
