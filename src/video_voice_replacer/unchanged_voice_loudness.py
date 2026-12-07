class UnchangedVoiceLoudness:
    def __init__(self, *, voice_path):
        self.matched_path = str(voice_path)

    def call(self):
        return self.matched_path

    def cleanup(self):
        pass

    def publish(self):
        pass
