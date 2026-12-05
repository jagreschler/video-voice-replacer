import json
import urllib.error
import urllib.request

from tests.audio_probe import peak, read_samples
from video_voice_replacer.cli import main
from video_voice_replacer.mock_speech_client import MockSpeechClient


def test_speak_missing_key_exits_without_a_prompt(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    prompted = []

    def confirmer(*, voice_id, character_count, estimated_dollars):
        prompted.append(character_count)
        return True

    monkeypatch.setattr(
        "video_voice_replacer.speak_command.confirm_speech_cost",
        confirmer,
    )
    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text(
        '[{"start": 0.0, "end": 1.0, "text": "hello"}]\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "voice.wav"

    exit_code = main(["speak", str(transcript_path), str(output_path)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert prompted == []
    assert "Continue?" not in captured.out
    assert "Continue?" not in captured.err
    assert "XAI_API_KEY" in captured.err
    assert not output_path.exists()


def test_speak_blank_key_exits_without_a_prompt(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "   ")
    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text(
        '[{"start": 0.0, "end": 1.0, "text": "hello"}]\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "voice.wav"

    exit_code = main(["speak", str(transcript_path), str(output_path)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Continue?" not in captured.out
    assert "XAI_API_KEY" in captured.err
    assert not output_path.exists()


def test_speak_cancel_exits_zero(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    monkeypatch.setattr("builtins.input", lambda: "no")
    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text(
        '[{"start": 0.0, "end": 1.0, "text": "hello"}]\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "voice.wav"

    exit_code = main(
        ["speak", str(transcript_path), str(output_path)],
        build_speech_client=_MockVoiceFactory(),
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "5 characters" in captured.out
    assert "Estimated cost: $0.000075" in captured.out
    assert "Continue? [y/N]" in captured.out
    assert "Cancelled." in captured.out
    assert not output_path.exists()


def test_speak_yes_skips_the_question(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")

    def explode():
        raise AssertionError("prompted")

    monkeypatch.setattr("builtins.input", explode)
    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text(
        '[{"start": 0.0, "end": 1.0, "text": "hello"}]\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "voice.wav"

    exit_code = main(
        ["speak", str(transcript_path), str(output_path), "--yes"],
        build_speech_client=_MockVoiceFactory(),
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert output_path.is_file()
    assert "Continue?" not in captured.out
    assert "Cancelled." not in captured.out
    assert "5 characters" in captured.out
    assert "Estimated cost: $0.000075" in captured.out


def test_mock_voice_speaks_without_a_key_or_a_prompt(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text(
        '[{"start": 0.0, "end": 1.0, "text": "hello"}]\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "voice.wav"

    exit_code = main(
        [
            "speak",
            str(transcript_path),
            str(output_path),
            "--mock-voice",
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert output_path.is_file()
    assert "Continue?" not in captured.out
    assert "dry run" in captured.out.lower()
    samples = read_samples(output_path)[0]
    assert peak(samples) > 3000


def test_speak_sends_the_chosen_voice(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path, output_path = _write_hello(tmp_path)
    seen = {}
    wav_bytes = MockSpeechClient().synthesize("hello")

    def capture(request, timeout=None):
        payload_text = request.data.decode("utf-8")
        seen["payload"] = json.loads(payload_text)
        return _ResponseBody(wav_bytes)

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
    transcript_path, output_path = _write_hello(tmp_path)
    seen = {}
    wav_bytes = MockSpeechClient().synthesize("hello")

    def capture(request, timeout=None):
        payload_text = request.data.decode("utf-8")
        seen["payload"] = json.loads(payload_text)
        return _ResponseBody(wav_bytes)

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
    transcript_path, output_path = _write_hello(tmp_path)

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
    transcript_path, output_path = _write_hello(tmp_path)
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


def _write_hello(tmp_path):
    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text(
        '[{"start": 0.0, "end": 1.0, "text": "hello"}]\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "voice.wav"
    return transcript_path, output_path


class _ResponseBody:
    def __init__(self, body):
        self.body = body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False


class _MockVoiceFactory:
    def __init__(self, *, duration_seconds=0.01):
        self.duration_seconds = duration_seconds

    def call(self):
        return MockSpeechClient(duration_seconds=self.duration_seconds)
