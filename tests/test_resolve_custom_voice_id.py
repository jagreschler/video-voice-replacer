import pytest

from tests.voice_sample_server import install_catalog_api
from tests.write_hello import write_hello
from video_voice_replacer.cli import main
from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.fixed_voice_catalog import FixedVoiceCatalog
from video_voice_replacer.listed_voice import ListedVoice
from video_voice_replacer.mock_speech_client import MockSpeechClient
from video_voice_replacer.resolve_voice import ResolveVoice
from video_voice_replacer.xai_voice_catalog import XaiVoiceCatalog


def test_check_accepts_a_custom_voice_id(monkeypatch):
    install_catalog_api(
        monkeypatch,
        voices=[{"voice_id": "eve", "name": "Eve"}],
        custom_voices=[
            {"voice_id": "nlbqfwie", "name": "Friendly Narrator"}
        ],
    )
    catalog = XaiVoiceCatalog(api_key="test-key")
    command = ResolveVoice(catalog=catalog, voice_id="nlbqfwie")

    resolved = command.call()

    assert resolved == "nlbqfwie"


def test_check_accepts_a_custom_voice_id_in_any_case(monkeypatch):
    install_catalog_api(
        monkeypatch,
        voices=[{"voice_id": "eve", "name": "Eve"}],
        custom_voices=[
            {"voice_id": "nlbqfwie", "name": "Friendly Narrator"}
        ],
    )
    catalog = XaiVoiceCatalog(api_key="test-key")
    command = ResolveVoice(catalog=catalog, voice_id="NLBQFWIE")

    resolved = command.call()

    assert resolved == "NLBQFWIE"


def test_unknown_voice_id_still_fails(monkeypatch):
    install_catalog_api(
        monkeypatch,
        voices=[{"voice_id": "eve", "name": "Eve"}],
        custom_voices=[
            {"voice_id": "nlbqfwie", "name": "Friendly Narrator"}
        ],
    )
    catalog = XaiVoiceCatalog(api_key="test-key")
    command = ResolveVoice(catalog=catalog, voice_id="nope")

    with pytest.raises(SpeechFailed) as caught:
        command.call()

    assert str(caught.value) == (
        "Unknown voice: nope. "
        "Run video-voice-replacer voices to see the choices."
    )


def test_a_failed_custom_list_does_not_reject_the_voice():
    catalog = _BuiltinOnlyCatalog()
    command = ResolveVoice(catalog=catalog, voice_id="nlbqfwie")

    resolved = command.call()

    assert resolved == "nlbqfwie"


def test_speak_accepts_a_custom_voice_id(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path, output_path = write_hello(tmp_path)
    custom = ListedVoice(voice_id="nlbqfwie", name="Friendly Narrator")
    eve = ListedVoice(voice_id="eve", name="Eve")
    catalog = FixedVoiceCatalog(voices=[eve], custom_voices=[custom])
    client = _RecordingClient()

    exit_code = main(
        [
            "speak",
            str(transcript_path),
            str(output_path),
            "--yes",
            "--voice",
            "nlbqfwie",
        ],
        build_speech_client=_Factory(client),
        voice_catalog=catalog,
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert client.texts == ["hello"]
    assert "Voice: nlbqfwie" in captured.out
    assert "Unknown voice" not in captured.err
    assert output_path.is_file()


class _BuiltinOnlyCatalog:
    def list_voices(self):
        voice = ListedVoice(voice_id="eve", name="Eve")
        return [voice]

    def list_custom_voices(self):
        raise SpeechFailed("Could not list xAI voices (500).")


class _RecordingClient:
    def __init__(self):
        self.texts = []

    def synthesize(self, text):
        self.texts.append(text)
        wav_bytes = MockSpeechClient().synthesize(text)
        return wav_bytes


class _Factory:
    def __init__(self, client):
        self.client = client

    def call(self):
        return self.client
