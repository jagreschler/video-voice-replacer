import array
import io
import wave

MOCK_SAMPLE_RATE = 16000


class MockSpeechClient:
    def __init__(self, *, duration_seconds=0.01):
        self.duration_seconds = duration_seconds
        self.texts = []
        self.markers = []

    def synthesize(self, text):
        self.texts.append(text)
        marker = len(self.texts) * 1000
        self.markers.append(marker)
        wav_bytes = _wav_bytes(
            duration_seconds=self.duration_seconds,
            marker=marker,
        )
        return wav_bytes


def _wav_bytes(*, duration_seconds, marker):
    frame_count = round(duration_seconds * MOCK_SAMPLE_RATE)
    samples = array.array("h", [marker] * frame_count)
    buffer = io.BytesIO()
    wav_file = wave.open(buffer, "wb")
    try:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(MOCK_SAMPLE_RATE)
        wav_file.writeframes(samples.tobytes())
    finally:
        wav_file.close()
    return buffer.getvalue()
