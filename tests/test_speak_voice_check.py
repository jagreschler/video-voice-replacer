import urllib.request

from tests.speak_fakes import voice_catalog
from tests.write_hello import write_hello
from video_voice_replacer.cli import main
from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.mock_speech_client import MockSpeechClient


def test_speak_unknown_voice_exits_before_the_cost_question(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path, output_path = write_hello(tmp_path)
    calls = []

    def explode(request, timeout=None):
        calls.append(request.full_url)
        raise AssertionError("called xAI")

    monkeypatch.setattr(urllib.request, "urlopen", explode)
    client = _RecordingClient()

    exit_code = main(
        [
            "speak",
            str(transcript_path),
            str(output_path),
            "--voice",
            "nope",
        ],
        build_speech_client=_Factory(client),
        voice_catalog=voice_catalog("eve", "liora"),
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert calls == []
    assert client.texts == []
    assert captured.err == (
        "Unknown voice: nope. "
        "Run video-voice-replacer voices to see the choices.\n"
    )
    assert "Continue?" not in captured.out
    assert "characters" not in captured.out
    assert "Estimated cost" not in captured.out
    assert not output_path.exists()


def test_voice_check_matches_ids_without_caring_about_case(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path, output_path = write_hello(tmp_path)
    client = _RecordingClient()

    exit_code = main(
        [
            "speak",
            str(transcript_path),
            str(output_path),
            "--yes",
            "--voice",
            "Liora",
        ],
        build_speech_client=_Factory(client),
        voice_catalog=voice_catalog("liora"),
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert client.texts == ["hello"]
    assert "Voice: Liora" in captured.out
    assert output_path.is_file()


def test_a_failed_voice_list_still_asks_the_cost(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    monkeypatch.setattr("builtins.input", lambda: "no")
    transcript_path, output_path = write_hello(tmp_path)
    client = _RecordingClient()

    class OfflineCatalog:
        def list_voices(self):
            raise SpeechFailed("Could not list xAI voices (500).")

    exit_code = main(
        ["speak", str(transcript_path), str(output_path), "--voice", "liora"],
        build_speech_client=_Factory(client),
        voice_catalog=OfflineCatalog(),
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert client.texts == []
    assert "Could not list" not in captured.out
    assert "Could not list" not in captured.err
    assert "Unknown voice" not in captured.err
    assert "Voice: liora" in captured.out
    assert "5 characters" in captured.out
    assert "Continue? [y/N]" in captured.out
    assert "Cancelled." in captured.out
    assert not output_path.exists()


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
