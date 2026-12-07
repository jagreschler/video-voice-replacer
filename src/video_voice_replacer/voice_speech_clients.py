from video_voice_replacer.build_speech_client import BuildSpeechClient


class VoiceSpeechClients:
    def __init__(self, *, mock_voice, api_key=None):
        self.mock_voice = mock_voice
        self.api_key = api_key

    def call(self, voice_id):
        builder = BuildSpeechClient(
            mock_voice=self.mock_voice,
            api_key=self.api_key,
            voice_id=voice_id,
        )
        client = builder.call()
        return client
