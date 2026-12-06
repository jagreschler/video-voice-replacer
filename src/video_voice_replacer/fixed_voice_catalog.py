class FixedVoiceCatalog:
    def __init__(self, *, voices):
        self.voices = voices

    def list_voices(self):
        voices = []
        for voice in self.voices:
            voices.append(voice)
        return voices
