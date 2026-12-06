import io
import json
import urllib.error

from tests.audio_probe import peak, read_samples
from tests.speech_response_body import SpeechResponseBody
from tests.voice_sample_server import forbid_cost_prompt, forbid_xai, install_voice_api
from video_voice_replacer.cli import main
from video_voice_replacer.mock_speech_client import MockSpeechClient

SAMPLE_TEXT = "Hi, this is how I sound reading your video."


def test_mock_voice_writes_one_wav_per_voice_without_a_key(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    forbid_xai(monkeypatch)
    forbid_cost_prompt(monkeypatch)
    output_directory = tmp_path / "samples"

    exit_code = main(
        ["sample-voices", "--mock-voice", "--out-dir", str(output_directory)]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert sorted(path.name for path in output_directory.glob("*.wav")) == [
        "ara.wav",
        "eve.wav",
    ]
    samples = read_samples(output_directory / "eve.wav")[0]
    assert peak(samples) > 3000
    assert "Continue?" not in captured.out
    assert "Estimated cost" not in captured.out
    assert "dry run" in captured.out.lower()
    assert f"Samples are in {output_directory}" in captured.out
    assert "Pick one with: video-voice-replacer speak --voice <id>" in captured.out


def test_cancel_writes_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    monkeypatch.setattr("builtins.input", lambda: "no")
    posts = []
    install_voice_api(monkeypatch, posts)
    output_directory = tmp_path / "samples"

    exit_code = main(["sample-voices", "--out-dir", str(output_directory)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert posts == []
    assert not output_directory.exists()
    assert "2 voices" in captured.out
    assert "86 characters" in captured.out
    assert "Estimated cost: $0.001290" in captured.out
    assert "Continue? [y/N]" in captured.out
    assert "Cancelled." in captured.out


def test_yes_skips_the_question(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    forbid_cost_prompt(monkeypatch)
    posts = []
    install_voice_api(monkeypatch, posts)
    output_directory = tmp_path / "samples"

    exit_code = main(
        ["sample-voices", "--yes", "--out-dir", str(output_directory)]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert [post["voice_id"] for post in posts] == ["eve", "ara"]
    assert posts[0]["text"] == SAMPLE_TEXT
    assert (output_directory / "eve.wav").is_file()
    assert (output_directory / "ara.wav").is_file()
    assert "Continue?" not in captured.out
    assert "Cancelled." not in captured.out
    assert "2 voices" in captured.out
    assert "86 characters" in captured.out
    assert "Estimated cost: $0.001290" in captured.out


def test_missing_key_exits_with_the_usual_message(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    forbid_xai(monkeypatch)
    forbid_cost_prompt(monkeypatch)
    output_directory = tmp_path / "samples"

    exit_code = main(["sample-voices", "--out-dir", str(output_directory)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert not output_directory.exists()
    assert captured.err == "Set XAI_API_KEY to your xAI API key.\n"
    assert "Continue?" not in captured.out
    assert "Continue?" not in captured.err


def test_a_failed_voice_is_reported_and_the_others_are_written(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    forbid_cost_prompt(monkeypatch)
    posts = []

    def speak(request):
        payload = json.loads(request.data.decode("utf-8"))
        posts.append(payload["voice_id"])
        if payload["voice_id"] == "ara":
            body = io.BytesIO(b'{"error": "unknown voice"}')
            raise urllib.error.HTTPError(
                request.full_url,
                404,
                "Not Found",
                None,
                body,
            )
        wav_bytes = MockSpeechClient(duration_seconds=0.01).synthesize("Hi")
        return SpeechResponseBody(wav_bytes)

    install_voice_api(monkeypatch, posts, speak=speak)
    output_directory = tmp_path / "samples"

    exit_code = main(
        ["sample-voices", "--yes", "--out-dir", str(output_directory)]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert posts == ["eve", "ara"]
    assert (output_directory / "eve.wav").is_file()
    assert not (output_directory / "ara.wav").exists()
    assert (
        "ara: Unknown voice. Run video-voice-replacer voices to see the choices."
        in captured.out
    )
    assert f"Samples are in {output_directory}" in captured.out
