from video_voice_replacer.errors import SpeechFailed


class RequireKnownVoice:
    def __init__(self, *, catalog, voice_id):
        self.catalog = catalog
        self.voice_id = voice_id

    def call(self):
        try:
            voices = self.catalog.list_voices()
        except SpeechFailed:
            return
        wanted = self.voice_id.casefold()
        for voice in voices:
            folded = voice.voice_id.casefold()
            if folded == wanted:
                return
        message = (
            f"Unknown voice: {self.voice_id}. "
            "Run video-voice-replacer voices to see the choices."
        )
        raise SpeechFailed(message)
