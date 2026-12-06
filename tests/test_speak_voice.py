import json
import urllib.error
import urllib.request

from tests.speech_response_body import SpeechResponseBody
from tests.write_hello import write_hello
from video_voice_replacer.cli import main
from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.fixed_voice_catalog import FixedVoiceCatalog
from video_voice_replacer.listed_voice import ListedVoice
from video_voice_replacer.mock_speech_client import MockSpeechClient


def test_speak_sends_the_chosen_voice(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path, output_path = write_hello(tmp_path)
    seen = {}
    wav_bytes = MockSpeechClient().synthesize("hello")

    def capture(request, timeout=None):
        payload_text = request.data.decode("utf-8")
        seen["payload"] = json.loads(payload_text)
        return SpeechResponseBody(wav_bytes)

    monkeypatch.setattr(
        "video_voice_replacer.xai_speech_client.urllib.request.urlopen",
        capture,
    )

    exit_code = main(
        [
            "speak",
            str(transcript_path),
            str(output_path),
            "--yes",
            "--voice",
            "Eve",
        ],
        voice_catalog=_catalog("eve"),
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert seen["payload"]["voice_id"] == "Eve"
    assert "Voice: Eve" in captured.out
    assert output_path.is_file()


def test_speak_defaults_to_eve(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path, output_path = write_hello(tmp_path)
    seen = {}
    wav_bytes = MockSpeechClient().synthesize("hello")

    def capture(request, timeout=None):
        payload_text = request.data.decode("utf-8")
        seen["payload"] = json.loads(payload_text)
        return SpeechResponseBody(wav_bytes)

    monkeypatch.setattr(
        "video_voice_replacer.xai_speech_client.urllib.request.urlopen",
        capture,
    )

    exit_code = main(
        ["speak", str(transcript_path), str(output_path), "--yes"],
        voice_catalog=_catalog("eve"),
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert seen["payload"]["voice_id"] == "eve"
    assert "Voice: eve" in captured.out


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
        voice_catalog=_catalog("eve", "liora"),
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
        voice_catalog=_catalog("liora"),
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


def test_mock_voice_ignores_the_chosen_voice(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    transcript_path, output_path = write_hello(tmp_path)
    calls = []

    def explode(request, timeout=None):
        calls.append(request.full_url)
        raise AssertionError("called xAI")

    monkeypatch.setattr(urllib.request, "urlopen", explode)

    exit_code = main(
        [
            "speak",
            str(transcript_path),
            str(output_path),
            "--mock-voice",
            "--voice",
            "nope",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert calls == []
    assert output_path.is_file()
    assert "dry run" in captured.out.lower()
    assert "Voice:" not in captured.out
    assert "Continue?" not in captured.out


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


def _catalog(*voice_ids):
    voices = []
    for voice_id in voice_ids:
        voice = ListedVoice(voice_id=voice_id, name=voice_id)
        voices.append(voice)
    catalog = FixedVoiceCatalog(voices=voices)
    return catalog
