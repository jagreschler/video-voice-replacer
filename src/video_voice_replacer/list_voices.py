from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.events import EVENT_VOICES_LISTED
from video_voice_replacer.voice_listing import VoiceListing

CUSTOM_LIST_NOTE = "Custom voices could not be loaded."


class ListVoices:
    def __init__(self, *, catalog, event_bus):
        self.catalog = catalog
        self.event_bus = event_bus

    def call(self):
        voices = self.catalog.list_voices()
        voice_ids = []
        for voice in voices:
            voice_ids.append(voice.voice_id)
        custom_voices, custom_list_note = _load_custom_voices(self.catalog)
        for voice in custom_voices:
            voice_ids.append(voice.voice_id)
        self.event_bus.publish(EVENT_VOICES_LISTED, voice_ids=voice_ids)
        listing = VoiceListing(
            voices=voices,
            custom_voices=custom_voices,
            custom_list_note=custom_list_note,
        )
        return listing


def _load_custom_voices(catalog):
    try:
        custom_voices = catalog.list_custom_voices()
    except SpeechFailed:
        return [], CUSTOM_LIST_NOTE
    return custom_voices, None
