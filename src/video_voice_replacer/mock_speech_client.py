import array
import io
import math
import wave

MOCK_SAMPLE_RATE = 16000
TONE_SECONDS = 0.4
TONE_AMPLITUDE = 8000
FADE_SECONDS = 0.005
LOW_TONE_HERTZ = 440
HIGH_TONE_HERTZ = 660


class MockSpeechClient:
    def __init__(self, *, duration_seconds=TONE_SECONDS):
        self.duration_seconds = duration_seconds
        self.texts = []

    def synthesize(self, text):
        self.texts.append(text)
        line_number = len(self.texts)
        tone_hertz = LOW_TONE_HERTZ
        if line_number % 2 == 0:
            tone_hertz = HIGH_TONE_HERTZ
        wav_bytes = _tone_wav(
            duration_seconds=self.duration_seconds,
            tone_hertz=tone_hertz,
        )
        return wav_bytes


def _tone_wav(*, duration_seconds, tone_hertz):
    frame_count = round(duration_seconds * MOCK_SAMPLE_RATE)
    fade_frames = round(FADE_SECONDS * MOCK_SAMPLE_RATE)
    if fade_frames * 2 > frame_count:
        fade_frames = frame_count // 2
    samples = array.array("h", [0] * frame_count)
    for index in range(frame_count):
        angle = 2 * math.pi * tone_hertz * index / MOCK_SAMPLE_RATE
        envelope = 1.0
        if fade_frames > 0 and index < fade_frames:
            envelope = index / fade_frames
        remaining = frame_count - 1 - index
        if fade_frames > 0 and remaining < fade_frames:
            end_envelope = remaining / fade_frames
            if end_envelope < envelope:
                envelope = end_envelope
        sample = round(math.sin(angle) * TONE_AMPLITUDE * envelope)
        samples[index] = sample
    buffer = io.BytesIO()
    wav_file = wave.open(buffer, "wb")
    try:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(MOCK_SAMPLE_RATE)
        wav_file.writeframes(samples.tobytes())
    finally:
        wav_file.close()
    wav_bytes = buffer.getvalue()
    return wav_bytes
