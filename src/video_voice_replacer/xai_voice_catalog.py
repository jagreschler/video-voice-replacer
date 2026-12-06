import json
import urllib.error
import urllib.request

from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.listed_voice import ListedVoice
from video_voice_replacer.xai_error_reason import read_error_reason

XAI_TTS_VOICES_URL = "https://api.x.ai/v1/tts/voices"


class XaiVoiceCatalog:
    def __init__(self, *, api_key):
        self.api_key = api_key

    def list_voices(self):
        request = urllib.request.Request(XAI_TTS_VOICES_URL, method="GET")
        request.add_header("Authorization", f"Bearer {self.api_key}")
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                body = response.read()
        except urllib.error.HTTPError as error:
            raise SpeechFailed(_http_failure_message(error)) from error
        except urllib.error.URLError as error:
            raise SpeechFailed("Could not reach xAI to list voices.") from error
        try:
            text = body.decode("utf-8")
            payload = json.loads(text)
            voices = _voices_from_payload(payload)
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as error:
            raise SpeechFailed(_unreadable_list_message()) from error
        return voices


def _voices_from_payload(payload):
    voices = []
    for item in payload["voices"]:
        voice = ListedVoice(voice_id=item["voice_id"], name=item["name"])
        voices.append(voice)
    return voices


def _unreadable_list_message():
    return "xAI sent back a voice list I couldn't read. Try again in a minute."


def _http_failure_message(error):
    if error.code == 401 or error.code == 403:
        return "xAI rejected the API key."
    reason = read_error_reason(error)
    if reason == "":
        return f"Could not list xAI voices ({error.code})."
    return f"Could not list xAI voices ({error.code}): {reason}"
