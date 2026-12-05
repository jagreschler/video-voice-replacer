import pytest
import torch

from video_voice_replacer.separation_device import SeparationDevice
from video_voice_replacer.voice_separator import VoiceSeparator


class FixedDevice:
    def __init__(self, name):
        self.name = name

    def call(self):
        return self.name


class FakeSeparator:
    def __init__(self, *, model, device, shifts, split, overlap, progress):
        self.model = model
        self.device = device
        self.samplerate = 16000
        self.fail = device == "mps"

    def separate_audio_file(self, track):
        if self.fail:
            raise RuntimeError("separation failed")
        silence = torch.zeros(2, 16)
        vocals = torch.full((2, 16), 0.2)
        sources = {
            "drums": silence,
            "bass": silence,
            "other": silence,
            "vocals": vocals,
        }
        origin = silence
        return origin, sources


def test_call_picks_mps_when_it_is_available(monkeypatch):
    monkeypatch.setattr(torch.backends.mps, "is_available", lambda: True)
    device = SeparationDevice()

    name = device.call()

    assert name == "mps"


def test_call_picks_cpu_when_mps_is_missing(monkeypatch):
    monkeypatch.setattr(torch.backends.mps, "is_available", lambda: False)
    device = SeparationDevice()

    name = device.call()

    assert name == "cpu"


def test_separate_uses_the_device_it_was_given(monkeypatch, tmp_path):
    seen = []

    def build_separator(**kwargs):
        seen.append(kwargs["device"])
        return FakeSeparator(**kwargs)

    monkeypatch.setattr("demucs.api.Separator", build_separator)
    audio_path = tmp_path / "mix.wav"
    audio_path.write_bytes(b"RIFF")
    separator = VoiceSeparator(separation_device=FixedDevice("cpu"))

    separator.separate(audio_path)

    assert seen == ["cpu"]


def test_separate_retries_on_cpu_when_mps_fails(monkeypatch, tmp_path):
    seen = []

    def build_separator(**kwargs):
        seen.append(kwargs["device"])
        return FakeSeparator(**kwargs)

    monkeypatch.setattr("demucs.api.Separator", build_separator)
    audio_path = tmp_path / "mix.wav"
    audio_path.write_bytes(b"RIFF")
    separator = VoiceSeparator(separation_device=FixedDevice("mps"))

    stems = separator.separate(audio_path)

    assert seen == ["mps", "cpu"]
    assert len(stems.voice_wav) > 0
    assert len(stems.background_wav) > 0


def test_separate_does_not_retry_a_cpu_failure(monkeypatch, tmp_path):
    seen = []

    def build_separator(**kwargs):
        seen.append(kwargs["device"])
        fake = FakeSeparator(**kwargs)
        fake.fail = True
        return fake

    monkeypatch.setattr("demucs.api.Separator", build_separator)
    audio_path = tmp_path / "mix.wav"
    audio_path.write_bytes(b"RIFF")
    separator = VoiceSeparator(separation_device=FixedDevice("cpu"))

    with pytest.raises(RuntimeError, match="separation failed"):
        separator.separate(audio_path)

    assert seen == ["cpu"]
