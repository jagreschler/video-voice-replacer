import os
import sys

from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.events import EventBus
from video_voice_replacer.list_voices import ListVoices
from video_voice_replacer.require_api_key import require_api_key
from video_voice_replacer.xai_voice_catalog import XaiVoiceCatalog


def run_list_voices(parsed):
    api_key = os.environ.get("XAI_API_KEY")
    try:
        stripped = require_api_key(api_key)
    except SpeechFailed as error:
        print(error, file=sys.stderr)
        return 1
    catalog = XaiVoiceCatalog(api_key=stripped)
    event_bus = EventBus()
    command = ListVoices(catalog=catalog, event_bus=event_bus)
    try:
        voices = command.call()
    except SpeechFailed as error:
        print(error, file=sys.stderr)
        return 1
    for voice in voices:
        print(f"{voice.voice_id}  {voice.name}")
    return 0
