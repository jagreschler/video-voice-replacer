import os
import sys

from video_voice_replacer.build_speech_client import BuildSpeechClient
from video_voice_replacer.cost_prompt import (
    accept_free_speech,
    accept_speech_cost,
    confirm_speech_cost,
)
from video_voice_replacer.errors import SpeechFailed, TranscriptUnreadable
from video_voice_replacer.events import EVENT_LINES_FITTED, EventBus
from video_voice_replacer.fit_clip_to_length import FitClipToLength
from video_voice_replacer.require_api_key import require_api_key
from video_voice_replacer.resolve_voice import ResolveVoice
from video_voice_replacer.speak_transcript import SpeakTranscript
from video_voice_replacer.voice_label import voice_label
from video_voice_replacer.wav_timeline import format_line_shift, shift_is_visible
from video_voice_replacer.xai_voice_catalog import XaiVoiceCatalog


def run_speak(parsed, build_speech_client, voice_catalog=None):
    typed = parsed.voice_id.strip()
    api_key = os.environ.get("XAI_API_KEY")
    resolved_id = typed
    if not parsed.mock_voice:
        try:
            resolver = _build_resolve_voice(
                voice_id=typed,
                api_key=api_key,
                voice_catalog=voice_catalog,
            )
            resolved_id = resolver.call()
        except SpeechFailed as error:
            print(error, file=sys.stderr)
            return 1
    factory = build_speech_client
    if factory is None:
        factory = BuildSpeechClient(
            mock_voice=parsed.mock_voice,
            api_key=api_key,
            voice_id=resolved_id,
        )
    try:
        speech_client = factory.call()
    except SpeechFailed as error:
        print(error, file=sys.stderr)
        return 1
    label = voice_label(typed=typed, resolved_id=resolved_id)
    event_bus = EventBus()
    fit_clip = None
    if not parsed.no_fit_timing:
        fit_clip = FitClipToLength
        event_bus.subscribe(EVENT_LINES_FITTED, print_fit_summary)
    if parsed.mock_voice:
        print("Free dry run. No speech is sent to xAI.")
        confirmer = accept_free_speech
    elif parsed.yes:
        confirmer = accept_speech_cost
    else:
        confirmer = confirm_speech_cost
    command = SpeakTranscript(
        transcript_path=parsed.transcript_path,
        output_path=parsed.output_path,
        event_bus=event_bus,
        speech_client=speech_client,
        confirmer=confirmer,
        voice_label=label,
        fit_clip=fit_clip,
    )
    try:
        timeline = command.call()
    except TranscriptUnreadable as error:
        print(error, file=sys.stderr)
        return 1
    except SpeechFailed as error:
        print(error, file=sys.stderr)
        return 1
    if timeline is None:
        print("Cancelled.")
    else:
        for shift in timeline.shifts:
            if shift_is_visible(shift):
                print(format_line_shift(shift))
    return 0


def print_fit_summary(details):
    fitted_count = details["fitted_count"]
    limit_count = details["limit_count"]
    line_word = "lines"
    if fitted_count == 1:
        line_word = "line"
    message = (
        f"Fitted {fitted_count} {line_word} to the original timing "
        f"({limit_count} hit the speed limit)."
    )
    print(message)


def _build_resolve_voice(*, voice_id, api_key, voice_catalog):
    catalog = voice_catalog
    if catalog is None:
        stripped = require_api_key(api_key)
        catalog = XaiVoiceCatalog(api_key=stripped)
    command = ResolveVoice(catalog=catalog, voice_id=voice_id)
    return command
