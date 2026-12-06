import json
import urllib.error
import urllib.parse
import urllib.request

from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.listed_voice import ListedVoice
from video_voice_replacer.xai_error_reason import read_error_reason

XAI_TTS_VOICES_URL = "https://api.x.ai/v1/tts/voices"
XAI_CUSTOM_VOICES_URL = "https://api.x.ai/v1/custom-voices"


class XaiVoiceCatalog:
    def __init__(self, *, api_key):
        self.api_key = api_key

    def list_voices(self):
        payload = _read_payload(self.api_key, XAI_TTS_VOICES_URL)
        voices = _voices_from_payload(payload)
        return voices

    def list_custom_voices(self):
        voices = []
        seen_ids = set()
        token = None
        seen_tokens = set()
        while True:
            if token in seen_tokens:
                return voices
            seen_tokens.add(token)
            url = _custom_voices_url(token)
            payload = _read_payload(self.api_key, url)
            page = _voices_from_payload(payload)
            for voice in page:
                if voice.voice_id in seen_ids:
                    continue
                seen_ids.add(voice.voice_id)
                voices.append(voice)
            token = _next_page_token(payload)
            if token is None:
                return voices


def _custom_voices_url(token):
    if token is None:
        return XAI_CUSTOM_VOICES_URL
    query = urllib.parse.urlencode({"pagination_token": token})
    url = f"{XAI_CUSTOM_VOICES_URL}?{query}"
    return url


def _next_page_token(payload):
    token = payload.get("pagination_token")
    if not isinstance(token, str):
        return None
    if token == "":
        return None
    return token


def _read_payload(api_key, url):
    request = urllib.request.Request(url, method="GET")
    request.add_header("Authorization", f"Bearer {api_key}")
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
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SpeechFailed(_unreadable_list_message()) from error
    if not isinstance(payload, dict):
        raise SpeechFailed(_unreadable_list_message())
    return payload


def _voices_from_payload(payload):
    voices = []
    try:
        items = payload["voices"]
        for item in items:
            voice = ListedVoice(voice_id=item["voice_id"], name=item["name"])
            voices.append(voice)
    except (KeyError, TypeError) as error:
        raise SpeechFailed(_unreadable_list_message()) from error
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
