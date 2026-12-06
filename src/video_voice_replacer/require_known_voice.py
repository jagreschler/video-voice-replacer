from video_voice_replacer.errors import SpeechFailed


class RequireKnownVoice:
    def __init__(self, *, catalog, voice_id):
        self.catalog = catalog
        self.voice_id = voice_id

    def call(self):
        voices = _voices_or_none(self.catalog.list_voices)
        if voices is None:
            return
        if _voice_is_listed(voices, self.voice_id):
            return
        custom_voices = _voices_or_none(self.catalog.list_custom_voices)
        if custom_voices is None:
            return
        if _voice_is_listed(custom_voices, self.voice_id):
            return
        message = (
            f"Unknown voice: {self.voice_id}. "
            "Run video-voice-replacer voices to see the choices."
        )
        raise SpeechFailed(message)


def _voices_or_none(load_voices):
    try:
        voices = load_voices()
    except SpeechFailed:
        return None
    return voices


def _voice_is_listed(voices, voice_id):
    wanted = voice_id.casefold()
    for voice in voices:
        folded = voice.voice_id.casefold()
        if folded == wanted:
            return True
    return False
