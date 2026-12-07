import tempfile
from pathlib import Path

from video_voice_replacer.errors import AudioUnreadable, MissingFfmpeg
from video_voice_replacer.ffmpeg_runner import MISSING_FFMPEG_MESSAGE
from video_voice_replacer.float_wav_writer import write_float_wav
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
        write_float_wav(stem_tensor, wav_path, sample_rate)
        audio_bytes = wav_path.read_bytes()
    finally:
        if wav_path.is_file():
            wav_path.unlink()
        temp_directory.rmdir()
    return audio_bytes
