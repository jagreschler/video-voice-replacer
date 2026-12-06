from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.events import EVENT_VOICES_LISTED

CUSTOM_LIST_NOTE = "Custom voices could not be loaded."


class ListVoices:
    def __init__(self, *, catalog, event_bus):
        self.catalog = catalog
        self.event_bus = event_bus
        self.custom_voices = []
        self.custom_list_note = ""

    def call(self):
        voices = self.catalog.list_voices()
        voice_ids = []
        for voice in voices:
            voice_ids.append(voice.voice_id)
        self.load_custom_voices()
        for voice in self.custom_voices:
            voice_ids.append(voice.voice_id)
        self.event_bus.publish(EVENT_VOICES_LISTED, voice_ids=voice_ids)
        return voices

    def load_custom_voices(self):
        try:
            custom_voices = self.catalog.list_custom_voices()
        except SpeechFailed:
            self.custom_voices = []
            self.custom_list_note = CUSTOM_LIST_NOTE
            return
        self.custom_voices = custom_voices
        self.custom_list_note = ""
