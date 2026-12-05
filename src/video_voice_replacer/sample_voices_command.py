import os
import sys
from pathlib import Path

from video_voice_replacer.cost_prompt import (
    accept_free_sample,
    accept_sample_cost,
    confirm_sample_cost,
)
from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.events import EventBus
from video_voice_replacer.fixed_voice_catalog import FixedVoiceCatalog
from video_voice_replacer.listed_voice import ListedVoice
from video_voice_replacer.require_api_key import require_api_key
from video_voice_replacer.sample_voices import SampleVoices
from video_voice_replacer.voice_client_factory import VoiceClientFactory
from video_voice_replacer.xai_voice_catalog import XaiVoiceCatalog

MOCK_SAMPLE_VOICES = [
    ListedVoice(voice_id="eve", name="Eve"),
    ListedVoice(voice_id="ara", name="Ara"),
]
PICK_A_VOICE = "Pick one with: video-voice-replacer speak --voice <id>"


def run_sample_voices(parsed):
    output_directory = parsed.output_directory
    if output_directory is None:
        output_directory = default_sample_directory()
    if parsed.mock_voice:
        catalog = FixedVoiceCatalog(voices=MOCK_SAMPLE_VOICES)
        api_key = None
        confirmer = accept_free_sample
    else:
        api_key = os.environ.get("XAI_API_KEY")
        try:
            stripped = require_api_key(api_key)
        except SpeechFailed as error:
            print(error, file=sys.stderr)
            return 1
        api_key = stripped
        catalog = XaiVoiceCatalog(api_key=api_key)
        if parsed.yes:
            confirmer = accept_sample_cost
        else:
            confirmer = confirm_sample_cost
    factory = VoiceClientFactory(mock_voice=parsed.mock_voice, api_key=api_key)
    event_bus = EventBus()
    command = SampleVoices(
        catalog=catalog,
        event_bus=event_bus,
        speech_client_factory=factory,
        confirmer=confirmer,
        sample_text=parsed.sample_text,
        output_directory=output_directory,
        force=parsed.force,
        report_saved_voice=report_saved_voice,
        report_failed_voice=report_failed_voice,
    )
    try:
        result = command.call()
    except SpeechFailed as error:
        print(error, file=sys.stderr)
        return 1
    if result is None:
        print("Cancelled.")
        return 0
    if len(result.written_voice_ids) == 0 and len(result.failed_voice_ids) == 0:
        print(f"All samples are already saved in {result.output_directory}")
        print(PICK_A_VOICE)
        return 0
    print(f"Samples are in {result.output_directory}")
    print(PICK_A_VOICE)
    if len(result.failed_voice_ids) > 0:
        return 1
    return 0


def default_sample_directory():
    home = Path.home()
    directory = home / "video-voice-replacer" / "voice-samples"
    return directory


def report_saved_voice(*, voice_id):
    print(f"{voice_id}: already saved")


def report_failed_voice(*, voice_id, message):
    print(f"{voice_id}: {message}")
