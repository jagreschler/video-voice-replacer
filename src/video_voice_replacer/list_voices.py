from video_voice_replacer.events import EVENT_VOICES_LISTED


class ListVoices:
    def __init__(self, *, catalog, event_bus):
        self.catalog = catalog
        self.event_bus = event_bus

    def call(self):
        voices = self.catalog.list_voices()
        voice_ids = []
        for voice in voices:
            voice_ids.append(voice.voice_id)
        self.event_bus.publish(EVENT_VOICES_LISTED, voice_ids=voice_ids)
        return voices
