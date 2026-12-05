import os
import sys

from video_voice_replacer.build_speech_client import BuildSpeechClient
from video_voice_replacer.cost_prompt import (
    accept_free_speech,
    accept_speech_cost,
    confirm_speech_cost,
)
from video_voice_replacer.errors import SpeechFailed, TranscriptUnreadable
from video_voice_replacer.events import EventBus
from video_voice_replacer.speak_transcript import SpeakTranscript
from video_voice_replacer.wav_timeline import format_line_shift


def run_speak(parsed, build_speech_client):
    voice_id = parsed.voice_id.strip()
    factory = build_speech_client
    if factory is None:
        api_key = os.environ.get("XAI_API_KEY")
        factory = BuildSpeechClient(
            mock_voice=parsed.mock_voice,
            api_key=api_key,
            voice_id=voice_id,
        )
    try:
        speech_client = factory.call()
    except SpeechFailed as error:
        print(error, file=sys.stderr)
        return 1
    event_bus = EventBus()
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
        voice_id=voice_id,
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
            print(format_line_shift(shift))
    return 0
