import subprocess

import pytest
import torch

from tests.audio_probe import peak, read_float_samples
from tests.media_probe import measure_duration, stream_codec_name
from video_voice_replacer.float_wav_writer import write_float_wav


def test_write_float_wav_keeps_a_peak_above_full_scale(tmp_path):
    loud = torch.full((2, 1600), 1.5)
    wav_path = tmp_path / "loud.wav"

    write_float_wav(loud, wav_path, 16000)

    samples, sample_rate = read_float_samples(wav_path)
    assert sample_rate == 16000
    assert stream_codec_name(wav_path, "a") == "pcm_f32le"
    assert measure_duration(wav_path) > 0
    assert peak(samples) == pytest.approx(1.5)
    decode = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(wav_path), "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    assert decode.returncode == 0, decode.stderr
