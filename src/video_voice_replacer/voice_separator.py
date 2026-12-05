import struct
import tempfile
from pathlib import Path

from video_voice_replacer.errors import AudioUnreadable, MissingFfmpeg
from video_voice_replacer.ffmpeg_runner import MISSING_FFMPEG_MESSAGE
from video_voice_replacer.separated_stems import SeparatedStems
from video_voice_replacer.separation_device import SeparationDevice

HTDEMUCS_MODEL = "htdemucs"
VOCALS_STEM = "vocals"
FFMPEG_MISSING_TEXT = "FFmpeg is not installed."


class VoiceSeparator:
    def __init__(self, model_name=HTDEMUCS_MODEL, separation_device=None):
        self.model_name = model_name
        if separation_device is None:
            separation_device = SeparationDevice()
        self.separation_device = separation_device

    def separate(self, audio_path):
        from demucs.api import LoadAudioError

        try:
            sources, sample_rate = self._read_sources(audio_path)
        except LoadAudioError as error:
            self._raise_load_error(audio_path, error)
        voice_tensor = sources[VOCALS_STEM]
        background_tensor = _background_tensor(sources)
        voice_wav = _wav_bytes(voice_tensor, sample_rate)
        background_wav = _wav_bytes(background_tensor, sample_rate)
        stems = SeparatedStems(voice_wav=voice_wav, background_wav=background_wav)
        return stems

    def _read_sources(self, audio_path):
        device_name = self.separation_device.call()
        try:
            sources, sample_rate = self._separate_on_device(audio_path, device_name)
        except Exception:
            if device_name != "mps":
                raise
            sources, sample_rate = self._separate_on_device(audio_path, "cpu")
        return sources, sample_rate

    def _separate_on_device(self, audio_path, device_name):
        from demucs.api import Separator

        separator = Separator(
            model=self.model_name,
            device=device_name,
            shifts=1,
            split=True,
            overlap=0.25,
            progress=False,
        )
        track = Path(audio_path)
        _origin, sources = separator.separate_audio_file(track)
        sample_rate = separator.samplerate
        return sources, sample_rate

    def _raise_load_error(self, audio_path, error):
        message = str(error)
        if FFMPEG_MISSING_TEXT in message:
            raise MissingFfmpeg(MISSING_FFMPEG_MESSAGE) from error
        raise AudioUnreadable(
            f"Could not read this audio file: {audio_path}"
        ) from error


def _background_tensor(sources):
    background = None
    for stem_name, stem_tensor in sources.items():
        if stem_name == VOCALS_STEM:
            continue
        if background is None:
            background = stem_tensor
            continue
        background = background + stem_tensor
    return background


def _wav_bytes(stem_tensor, sample_rate):
    temp_directory = Path(tempfile.mkdtemp())
    wav_path = temp_directory / "stem.wav"
    try:
        _write_float_wav(stem_tensor, wav_path, sample_rate)
        audio_bytes = wav_path.read_bytes()
    finally:
        if wav_path.is_file():
            wav_path.unlink()
        temp_directory.rmdir()
    return audio_bytes


def _write_float_wav(stem_tensor, wav_path, sample_rate):
    frames = _float_frames(stem_tensor)
    channel_count = frames.shape[1]
    frame_count = frames.shape[0]
    data = frames.tobytes()
    bits_per_sample = 32
    byte_rate = sample_rate * channel_count * bits_per_sample // 8
    block_align = channel_count * bits_per_sample // 8
    audio_format = 3
    fmt = struct.pack(
        "<HHIIHH",
        audio_format,
        channel_count,
        sample_rate,
        byte_rate,
        block_align,
        bits_per_sample,
    )
    fact = struct.pack("<I", frame_count)
    chunks = [(b"fmt ", fmt), (b"fact", fact), (b"data", data)]
    riff_size = 4
    for chunk_name, content in chunks:
        chunk_header = 8 + len(content)
        riff_size = riff_size + chunk_header
    with wav_path.open("wb") as wav_file:
        wav_file.write(b"RIFF")
        wav_file.write(struct.pack("<I", riff_size))
        wav_file.write(b"WAVE")
        for chunk_name, content in chunks:
            wav_file.write(chunk_name)
            wav_file.write(struct.pack("<I", len(content)))
            wav_file.write(content)


def _float_frames(stem_tensor):
    detached = stem_tensor.detach()
    transposed = detached.transpose(0, 1)
    contiguous = transposed.contiguous()
    cpu_tensor = contiguous.cpu()
    sample_array = cpu_tensor.numpy()
    frames = sample_array.astype("<f4")
    return frames
