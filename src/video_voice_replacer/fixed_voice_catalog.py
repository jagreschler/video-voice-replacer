class FixedVoiceCatalog:
    def __init__(self, *, voices, custom_voices=None):
        self.voices = voices
        if custom_voices is None:
            custom_voices = []
        self.custom_voices = custom_voices

    def list_voices(self):
        voices = list(self.voices)
        return voices

    def list_custom_voices(self):
        voices = list(self.custom_voices)
        return voices
