import json

from tests.speak_fakes import named_catalog
from tests.speech_response_body import SpeechResponseBody
from tests.write_hello import write_hello
from video_voice_replacer.cli import main
from video_voice_replacer.mock_speech_client import MockSpeechClient


def test_speak_sends_the_id_for_a_custom_name(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path, output_path = write_hello(tmp_path)
    seen = _capture_speech(monkeypatch)
    catalog = named_catalog(
        [("eve", "Eve")],
        [("nlbqfwie", "Jason Narrator")],
    )

    exit_code = main(
        [
            "speak",
            str(transcript_path),
            str(output_path),
            "--yes",
            "--voice",
            "Jason Narrator",
        ],
        voice_catalog=catalog,
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert seen["voice_id"] == "nlbqfwie"
    assert "Voice: Jason Narrator (nlbqfwie)" in captured.out
    assert "Unknown voice" not in captured.err
    assert output_path.is_file()


def test_speak_rejects_a_shared_custom_name_before_the_cost(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path, output_path = write_hello(tmp_path)
    calls = _forbid_speech(monkeypatch)
    catalog = named_catalog(
        [("eve", "Eve")],
        [("abc123xy", "Jason Narrator"), ("nlbqfwie", "Jason Narrator")],
    )

    exit_code = main(
        [
            "speak",
            str(transcript_path),
            str(output_path),
            "--voice",
            "Jason Narrator",
        ],
        voice_catalog=catalog,
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert calls == []
    assert captured.err == (
        "More than one custom voice is named Jason Narrator: "
        "abc123xy, nlbqfwie. Use the id instead.\n"
    )
    assert "Continue?" not in captured.out
    assert "Estimated cost" not in captured.out
    assert not output_path.exists()


def test_speak_keeps_the_voice_line_for_an_id(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path, output_path = write_hello(tmp_path)
    seen = _capture_speech(monkeypatch)
    catalog = named_catalog(
        [("eve", "Eve")],
        [("nlbqfwie", "Jason Narrator")],
    )

    exit_code = main(
        [
            "speak",
            str(transcript_path),
            str(output_path),
            "--yes",
            "--voice",
            "nlbqfwie",
        ],
        voice_catalog=catalog,
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert seen["voice_id"] == "nlbqfwie"
    assert "Voice: nlbqfwie" in captured.out
    assert "Jason Narrator" not in captured.out
    assert output_path.is_file()


def _capture_speech(monkeypatch):
    seen = {}
    wav_bytes = MockSpeechClient().synthesize("hello")

    def capture(request, timeout=None):
        payload = json.loads(request.data.decode("utf-8"))
        seen["voice_id"] = payload["voice_id"]
        return SpeechResponseBody(wav_bytes)

    monkeypatch.setattr(
        "video_voice_replacer.xai_speech_client.urllib.request.urlopen",
        capture,
    )
    return seen


def _forbid_speech(monkeypatch):
    calls = []

    def explode(request, timeout=None):
        calls.append(request.full_url)
        raise AssertionError("called xAI")

    monkeypatch.setattr(
        "video_voice_replacer.xai_speech_client.urllib.request.urlopen",
        explode,
    )
    return calls
