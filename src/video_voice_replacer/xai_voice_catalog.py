import json
import urllib.error
import urllib.request

from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.listed_voice import ListedVoice

XAI_TTS_VOICES_URL = "https://api.x.ai/v1/tts/voices"


class XaiVoiceCatalog:
    def __init__(self, *, api_key):
        self.api_key = api_key

    def list_voices(self):
        request = urllib.request.Request(XAI_TTS_VOICES_URL, method="GET")
        request.add_header("Authorization", f"Bearer {self.api_key}")
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload_text = response.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            raise SpeechFailed(_http_failure_message(error)) from error
        except urllib.error.URLError as error:
            raise SpeechFailed("Could not reach xAI to list voices.") from error
        payload = json.loads(payload_text)
        voices = []
        for item in payload["voices"]:
            voice = ListedVoice(voice_id=item["voice_id"], name=item["name"])
            voices.append(voice)
        return voices


def _http_failure_message(error):
    if error.code == 401 or error.code == 403:
        return "xAI rejected the API key."
    return f"Could not list xAI voices ({error.code})."
