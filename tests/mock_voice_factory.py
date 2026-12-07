from video_voice_replacer.mock_speech_client import MockSpeechClient


class MockVoiceFactory:
    def __init__(self, *, duration_seconds=0.01):
        self.duration_seconds = duration_seconds

    def call(self):
        return MockSpeechClient(duration_seconds=self.duration_seconds)
