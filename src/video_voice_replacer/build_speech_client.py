from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.mock_speech_client import MockSpeechClient
from video_voice_replacer.xai_speech_client import XaiSpeechClient


class BuildSpeechClient:
    def __init__(self, *, mock_voice, api_key=None):
        self.mock_voice = mock_voice
        self.api_key = api_key

    def call(self):
        if self.mock_voice:
            client = MockSpeechClient()
            return client
        if self.api_key is None:
            raise SpeechFailed("Set XAI_API_KEY to your xAI API key.")
        stripped = self.api_key.strip()
        if stripped == "":
            raise SpeechFailed("Set XAI_API_KEY to your xAI API key.")
        client = XaiSpeechClient(api_key=stripped)
        return client
