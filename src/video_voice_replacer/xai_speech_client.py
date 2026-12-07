import json
import urllib.error
import urllib.request

from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.xai_error_reason import read_error_reason

XAI_TTS_URL = "https://api.x.ai/v1/tts"
XAI_TTS_VOICE_ID = "eve"
XAI_TTS_LANGUAGE = "en"
XAI_TTS_SAMPLE_RATE = 24000


class XaiSpeechClient:
    def __init__(self, *, api_key, voice_id=XAI_TTS_VOICE_ID):
        self.api_key = api_key
        self.voice_id = voice_id

    def synthesize(self, text):
        payload = {
            "text": text,
            "voice_id": self.voice_id,
            "language": XAI_TTS_LANGUAGE,
            "output_format": {
                "codec": "wav",
                "sample_rate": XAI_TTS_SAMPLE_RATE,
            },
        }
        payload_text = json.dumps(payload)
        body = payload_text.encode("utf-8")
        request = urllib.request.Request(
            XAI_TTS_URL,
            data=body,
            method="POST",
        )
        request.add_header("Authorization", f"Bearer {self.api_key}")
        request.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                wav_bytes = response.read()
        except urllib.error.HTTPError as error:
            raise SpeechFailed(_http_failure_message(error)) from error
        except urllib.error.URLError as error:
            raise SpeechFailed("Could not reach xAI text-to-speech.") from error
        return wav_bytes


def _http_failure_message(error):
    if error.code == 401 or error.code == 403:
        return "xAI rejected the API key."
    reason = read_error_reason(error)
    if reason == "":
        return f"xAI text-to-speech failed ({error.code})."
    return f"xAI text-to-speech failed ({error.code}): {reason}"
