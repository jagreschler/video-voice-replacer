import json
import urllib.error
import urllib.request

from tests.speech_response_body import SpeechResponseBody
from tests.write_hello import write_hello
from video_voice_replacer.cli import main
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
        ]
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
        ["speak", str(transcript_path), str(output_path), "--yes"]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert seen["payload"]["voice_id"] == "eve"
    assert "Voice: eve" in captured.out


def test_speak_unknown_voice_tells_the_user_to_list_voices(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path, output_path = write_hello(tmp_path)

    def reject(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url,
            404,
            "Not Found",
            None,
            None,
        )

    monkeypatch.setattr(
        "video_voice_replacer.xai_speech_client.urllib.request.urlopen",
        reject,
    )

    exit_code = main(
        [
            "speak",
            str(transcript_path),
            str(output_path),
            "--yes",
            "--voice",
            "nope",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "video-voice-replacer voices" in captured.err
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
