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
        listing = command.call()
    except SpeechFailed as error:
        print(error, file=sys.stderr)
        return 1
    for voice in listing.voices:
        print(f"{voice.voice_id}  {voice.name}")
    print_custom_voices(listing)
    return 0


def print_custom_voices(listing):
    if listing.custom_list_note is not None:
        print(listing.custom_list_note)
        return
    if len(listing.custom_voices) == 0:
        return
    print("")
    print("Custom voices")
    for voice in listing.custom_voices:
        print(f"{voice.voice_id}  {voice.name}")
