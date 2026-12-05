import json
import urllib.error
import urllib.request

from video_voice_replacer.cli import main


def test_voices_prints_each_voice(monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    voices = [
        {"voice_id": "eve", "name": "Eve"},
        {"voice_id": "ara", "name": "Ara"},
    ]
    seen = {}

    def succeed(request, timeout=None):
        seen["url"] = request.full_url
        seen["method"] = request.get_method()
        seen["authorization"] = request.get_header("Authorization")
        body = json.dumps({"voices": voices}).encode("utf-8")
        return _ResponseBody(body)

    monkeypatch.setattr(urllib.request, "urlopen", succeed)

    exit_code = main(["voices"])

    captured = capsys.readouterr()
    lines = captured.out.splitlines()
    assert exit_code == 0
    assert seen["url"] == "https://api.x.ai/v1/tts/voices"
    assert seen["method"] == "GET"
    assert seen["authorization"] == "Bearer test-key"
    for voice in voices:
        line = f"{voice['voice_id']}  {voice['name']}"
        assert line in lines
    assert "Continue?" not in captured.out
    assert "Estimated cost" not in captured.out


def test_voices_missing_key_exits_and_calls_nothing(monkeypatch, capsys):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    calls = []

    def explode(request, timeout=None):
        calls.append(request.full_url)
        raise AssertionError("called xAI")

    monkeypatch.setattr(urllib.request, "urlopen", explode)

    exit_code = main(["voices"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert calls == []
    assert "XAI_API_KEY" in captured.err


def test_voices_blank_key_exits_and_calls_nothing(monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "   ")
    calls = []

    def explode(request, timeout=None):
        calls.append(request.full_url)
        raise AssertionError("called xAI")

    monkeypatch.setattr(urllib.request, "urlopen", explode)

    exit_code = main(["voices"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert calls == []
    assert "XAI_API_KEY" in captured.err


def test_voices_rejected_key_exits(monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")

    def reject(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url,
            401,
            "Unauthorized",
            None,
            None,
        )

    monkeypatch.setattr(urllib.request, "urlopen", reject)

    exit_code = main(["voices"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "rejected the API key" in captured.err
    assert captured.out == ""


def test_voices_forbidden_key_exits(monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")

    def reject(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url,
            403,
            "Forbidden",
            None,
            None,
        )

    monkeypatch.setattr(urllib.request, "urlopen", reject)

    exit_code = main(["voices"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "rejected the API key" in captured.err


def test_voices_malformed_json_exits_without_a_traceback(monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")

    def succeed(request, timeout=None):
        return _ResponseBody(b"this is not json")

    monkeypatch.setattr(urllib.request, "urlopen", succeed)

    exit_code = main(["voices"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.err == (
        "xAI sent back a voice list I couldn't read. Try again in a minute.\n"
    )
    assert "Traceback" not in captured.err
    assert "Traceback" not in captured.out
    assert captured.out == ""


def test_voices_network_failure_exits(monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")

    def offline(request, timeout=None):
        raise urllib.error.URLError("network down")

    monkeypatch.setattr(urllib.request, "urlopen", offline)

    exit_code = main(["voices"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Could not reach xAI" in captured.err
    assert captured.out == ""


class _ResponseBody:
    def __init__(self, body):
        self.body = body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False
