import os
import subprocess

import pytest
import torch

from demucs.api import LoadAudioError
from tests.audio_probe import peak, read_float_samples
from tests.media_probe import measure_duration, stream_codec_name
from video_voice_replacer.errors import AudioUnreadable, MissingFfmpeg
from video_voice_replacer.voice_separator import VoiceSeparator


class FakeSeparator:
    def __init__(self, *, model, device, shifts, split, overlap, progress):
        self.model = model
        self.device = device
        self.shifts = shifts
        self.split = split
        self.overlap = overlap
        self.progress = progress
        self.samplerate = 16000
        self.tracks = []
        self.sources = None
        self.load_error = None

    def separate_audio_file(self, track):
        self.tracks.append(track)
        if self.load_error is not None:
            raise self.load_error
        origin = torch.zeros(2, 1600)
        return origin, self.sources


def test_separate_keeps_the_voice_out_of_the_background(monkeypatch, tmp_path):
    monkeypatch.setattr(torch.backends.mps, "is_available", lambda: False)
    vocals = torch.full((2, 1600), 0.4)
    silence = torch.zeros(2, 1600)
    fake = FakeSeparator(
        model="unset",
        device="unset",
        shifts=0,
        split=False,
        overlap=0,
        progress=True,
    )
    fake.sources = {
        "drums": silence,
        "bass": silence.clone(),
        "other": silence.clone(),
        "vocals": vocals,
    }

    def build_separator(**kwargs):
        fake.__init__(**kwargs)
        fake.sources = {
            "drums": silence,
            "bass": silence.clone(),
            "other": silence.clone(),
            "vocals": vocals,
        }
        return fake

    monkeypatch.setattr(
        "demucs.api.Separator",
        build_separator,
    )
    audio_path = tmp_path / "mix.wav"
    audio_path.write_bytes(b"RIFF")
    separator = VoiceSeparator()

    stems = separator.separate(audio_path)

    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "background.wav"
    voice_path.write_bytes(stems.voice_wav)
    background_path.write_bytes(stems.background_wav)
    voice_samples, voice_rate = read_float_samples(voice_path)
    background_samples, background_rate = read_float_samples(background_path)
    assert fake.model == "htdemucs"
    assert fake.device == "cpu"
    assert fake.tracks == [audio_path]
    assert voice_rate == 16000
    assert background_rate == 16000
    assert peak(voice_samples) > 0
    assert peak(background_samples) == 0
    voice_duration = measure_duration(voice_path)
    background_duration = measure_duration(background_path)
    assert voice_duration == background_duration


def test_separate_puts_the_other_stems_in_the_background(monkeypatch, tmp_path):
    silence = torch.zeros(2, 1600)
    drums = torch.full((2, 1600), 0.25)
    fake = FakeSeparator(
        model="htdemucs",
        device="cpu",
        shifts=1,
        split=True,
        overlap=0.25,
        progress=False,
    )
    fake.sources = {
        "drums": drums,
        "bass": silence,
        "other": silence.clone(),
        "vocals": silence.clone(),
    }
    monkeypatch.setattr("demucs.api.Separator", lambda **kwargs: fake)
    audio_path = tmp_path / "mix.wav"
    audio_path.write_bytes(b"RIFF")
    separator = VoiceSeparator()

    stems = separator.separate(audio_path)

    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "background.wav"
    voice_path.write_bytes(stems.voice_wav)
    background_path.write_bytes(stems.background_wav)
    voice_samples, _voice_rate = read_float_samples(voice_path)
    background_samples, _background_rate = read_float_samples(background_path)
    assert peak(voice_samples) == 0
    assert peak(background_samples) > 0


def test_separate_keeps_a_loud_stem_at_the_same_level(monkeypatch, tmp_path):
    loud = torch.full((2, 1600), 1.5)
    silence = torch.zeros(2, 1600)
    fake = FakeSeparator(
        model="htdemucs",
        device="cpu",
        shifts=1,
        split=True,
        overlap=0.25,
        progress=False,
    )
    fake.sources = {
        "drums": loud,
        "bass": silence,
        "other": silence.clone(),
        "vocals": silence.clone(),
    }
    monkeypatch.setattr("demucs.api.Separator", lambda **kwargs: fake)
    audio_path = tmp_path / "mix.wav"
    audio_path.write_bytes(b"RIFF")
    separator = VoiceSeparator()

    stems = separator.separate(audio_path)

    background_path = tmp_path / "background.wav"
    background_path.write_bytes(stems.background_wav)
    samples, sample_rate = read_float_samples(background_path)
    assert sample_rate == 16000
    assert stream_codec_name(background_path, "a") == "pcm_f32le"
    assert measure_duration(background_path) > 0
    assert peak(samples) == pytest.approx(1.5)
    decode = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(background_path), "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    assert decode.returncode == 0, decode.stderr


def test_separate_reports_audio_demucs_cannot_read(monkeypatch, tmp_path):
    fake = FakeSeparator(
        model="htdemucs",
        device="cpu",
        shifts=1,
        split=True,
        overlap=0.25,
        progress=False,
    )
    fake.load_error = LoadAudioError("FFmpeg could not read the file.")
    monkeypatch.setattr("demucs.api.Separator", lambda **kwargs: fake)
    audio_path = tmp_path / "notes.wav"
    audio_path.write_text("not audio")
    separator = VoiceSeparator()

    with pytest.raises(AudioUnreadable, match="Could not read") as raised:
        separator.separate(audio_path)

    message = str(raised.value)
    assert str(audio_path) in message


def test_separate_reports_a_missing_ffmpeg(monkeypatch, tmp_path):
    fake = FakeSeparator(
        model="htdemucs",
        device="cpu",
        shifts=1,
        split=True,
        overlap=0.25,
        progress=False,
    )
    fake.load_error = LoadAudioError(
        "When trying to load using ffmpeg, got the following error: "
        "FFmpeg is not installed."
    )
    monkeypatch.setattr("demucs.api.Separator", lambda **kwargs: fake)
    audio_path = tmp_path / "mix.wav"
    audio_path.write_bytes(b"RIFF")
    separator = VoiceSeparator()

    with pytest.raises(MissingFfmpeg, match="ffmpeg is not installed"):
        separator.separate(audio_path)


@pytest.mark.skipif(
    os.environ.get("RUN_REAL_DEMUCS") != "1",
    reason="Downloads the htdemucs model. Set RUN_REAL_DEMUCS=1 to run it.",
)
def test_real_htdemucs_writes_a_voice_and_a_background(speech_audio, tmp_path, monkeypatch):
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    separator = VoiceSeparator()

    stems = separator.separate(speech_audio)

    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "background.wav"
    voice_path.write_bytes(stems.voice_wav)
    background_path.write_bytes(stems.background_wav)
    input_duration = measure_duration(speech_audio)
    voice_duration = measure_duration(voice_path)
    background_duration = measure_duration(background_path)
    assert voice_path.is_file()
    assert background_path.is_file()
    assert abs(voice_duration - input_duration) < 0.05
    assert abs(background_duration - input_duration) < 0.05
