from video_voice_replacer.mock_speech_client import MockSpeechClient
from video_voice_replacer.xai_speech_client import XaiSpeechClient


class VoiceClientFactory:
    def __init__(self, *, mock_voice, api_key=None):
        self.mock_voice = mock_voice
        self.api_key = api_key

    def call(self, voice_id):
        if self.mock_voice:
            client = MockSpeechClient()
            return client
        client = XaiSpeechClient(api_key=self.api_key, voice_id=voice_id)
        return client
