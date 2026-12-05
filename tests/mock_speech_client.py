import io
import wave


class MockSpeechClient:
    def __init__(self, *, api_key=None):
        self.api_key = api_key
        self.texts = []

    def synthesize(self, text):
        self.texts.append(text)
        wav_bytes = _silent_wav_bytes()
        return wav_bytes


def _silent_wav_bytes():
    buffer = io.BytesIO()
    wav_file = wave.open(buffer, "wb")
    try:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(16000)
        frames = b"\x00\x00" * 160
        wav_file.writeframes(frames)
    finally:
        wav_file.close()
    return buffer.getvalue()
