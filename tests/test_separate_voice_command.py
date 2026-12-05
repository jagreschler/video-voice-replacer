from tests.audio_probe import constant_wav_bytes
from video_voice_replacer.cli import main
from video_voice_replacer.errors import AudioUnreadable
from video_voice_replacer.separated_stems import SeparatedStems


def test_separate_voice_writes_both_wavs(speech_audio, tmp_path, monkeypatch):
    voice_wav = constant_wav_bytes(1000)
    background_wav = constant_wav_bytes(4000)

    class FakeVoiceSeparator:
        def separate(self, audio_path):
            return SeparatedStems(voice_wav=voice_wav, background_wav=background_wav)

    monkeypatch.setattr(
        "video_voice_replacer.voice_separator.VoiceSeparator",
        FakeVoiceSeparator,
    )
    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "background.wav"

    exit_code = main(
        [
            "separate-voice",
            str(speech_audio),
            "--voice",
            str(voice_path),
            "--background",
            str(background_path),
        ]
    )

    assert exit_code == 0
    assert voice_path.read_bytes() == voice_wav
    assert background_path.read_bytes() == background_wav


def test_separate_voice_reports_a_missing_audio_file(tmp_path, capsys):
    audio_path = tmp_path / "missing.wav"
    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "background.wav"

    exit_code = main(
        [
            "separate-voice",
            str(audio_path),
            "--voice",
            str(voice_path),
            "--background",
            str(background_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "does not exist" in captured.err
    assert not voice_path.exists()
    assert not background_path.exists()


def test_separate_voice_reports_audio_that_is_not_audio(
    speech_audio, tmp_path, capsys, monkeypatch
):
    class UndecodableSeparator:
        def separate(self, audio_path):
            raise AudioUnreadable(
                f"Could not read this audio file: {audio_path}"
            )

    monkeypatch.setattr(
        "video_voice_replacer.voice_separator.VoiceSeparator",
        UndecodableSeparator,
    )
    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "background.wav"

    exit_code = main(
        [
            "separate-voice",
            str(speech_audio),
            "--voice",
            str(voice_path),
            "--background",
            str(background_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Could not read" in captured.err
    assert "Could not separate" not in captured.err
    assert not voice_path.exists()
    assert not background_path.exists()


def test_separate_voice_reports_a_separation_failure(
    speech_audio, tmp_path, capsys, monkeypatch
):
    class FailingSeparator:
        def separate(self, audio_path):
            raise RuntimeError("out of memory")

    monkeypatch.setattr(
        "video_voice_replacer.voice_separator.VoiceSeparator",
        FailingSeparator,
    )
    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "background.wav"

    exit_code = main(
        [
            "separate-voice",
            str(speech_audio),
            "--voice",
            str(voice_path),
            "--background",
            str(background_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert f"Could not separate the voice in {speech_audio}: out of memory" in captured.err
    assert not voice_path.exists()
    assert not background_path.exists()


def test_separate_voice_leaves_no_voice_file_when_the_background_cannot_be_written(
    speech_audio, tmp_path, capsys, monkeypatch
):
    voice_wav = constant_wav_bytes(1000)
    background_wav = constant_wav_bytes(4000)

    class FakeVoiceSeparator:
        def separate(self, audio_path):
            return SeparatedStems(voice_wav=voice_wav, background_wav=background_wav)

    monkeypatch.setattr(
        "video_voice_replacer.voice_separator.VoiceSeparator",
        FakeVoiceSeparator,
    )
    voice_path = tmp_path / "voice.wav"
    background_path = tmp_path / "missing-folder" / "background.wav"

    exit_code = main(
        [
            "separate-voice",
            str(speech_audio),
            "--voice",
            str(voice_path),
            "--background",
            str(background_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Could not separate" in captured.err
    assert not voice_path.exists()
    assert not background_path.exists()
