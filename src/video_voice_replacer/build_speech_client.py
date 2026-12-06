from video_voice_replacer.mock_speech_client import MockSpeechClient
from video_voice_replacer.require_api_key import require_api_key
from video_voice_replacer.xai_speech_client import XAI_TTS_VOICE_ID, XaiSpeechClient


class BuildSpeechClient:
    def __init__(self, *, mock_voice, api_key=None, voice_id=XAI_TTS_VOICE_ID):
        self.mock_voice = mock_voice
        self.api_key = api_key
        self.voice_id = voice_id

    def call(self, voice_id=None):
        chosen_voice_id = self.voice_id
        if voice_id is not None:
            chosen_voice_id = voice_id
        if self.mock_voice:
            client = MockSpeechClient()
            return client
        stripped = require_api_key(self.api_key)
        client = XaiSpeechClient(api_key=stripped, voice_id=chosen_voice_id)
        return client
