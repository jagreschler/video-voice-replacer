from pathlib import Path

from tests.voice_sample_server import forbid_cost_prompt, forbid_xai, install_voice_api
from video_voice_replacer.cli import main


def test_saved_samples_are_not_regenerated_and_cost_nothing(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    forbid_xai(monkeypatch)
    forbid_cost_prompt(monkeypatch)
    output_directory = tmp_path / "samples"
    output_directory.mkdir()
    eve_path = output_directory / "eve.wav"
    ara_path = output_directory / "ara.wav"
    eve_path.write_bytes(b"keep-eve")
    ara_path.write_bytes(b"keep-ara")

    exit_code = main(
        [
            "sample-voices",
            "--mock-voice",
            "--yes",
            "--out-dir",
            str(output_directory),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert eve_path.read_bytes() == b"keep-eve"
    assert ara_path.read_bytes() == b"keep-ara"
    assert "eve: already saved" in captured.out
    assert "ara: already saved" in captured.out
    assert f"All samples are already saved in {output_directory}" in captured.out
    assert "Estimated cost" not in captured.out
    assert "Continue?" not in captured.out
    assert "dry run" not in captured.out.lower()


def test_cost_line_counts_only_missing_voices(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    forbid_cost_prompt(monkeypatch)
    posts = []
    install_voice_api(monkeypatch, posts)
    output_directory = tmp_path / "samples"
    output_directory.mkdir()
    eve_path = output_directory / "eve.wav"
    eve_path.write_bytes(b"keep-eve")

    exit_code = main(
        [
            "sample-voices",
            "--yes",
            "--text",
            "Hi",
            "--out-dir",
            str(output_directory),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert eve_path.read_bytes() == b"keep-eve"
    assert (output_directory / "ara.wav").is_file()
    assert [post["voice_id"] for post in posts] == ["ara"]
    assert posts[0]["text"] == "Hi"
    assert "eve: already saved" in captured.out
    assert "1 voice" in captured.out
    assert "2 voices" not in captured.out
    assert "2 characters" in captured.out
    assert "Estimated cost: $0.000030" in captured.out
    assert "Continue?" not in captured.out


def test_force_regenerates_saved_voices(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    forbid_cost_prompt(monkeypatch)
    posts = []
    install_voice_api(monkeypatch, posts)
    output_directory = tmp_path / "samples"
    output_directory.mkdir()
    eve_path = output_directory / "eve.wav"
    eve_path.write_bytes(b"keep-eve")

    exit_code = main(
        ["sample-voices", "--yes", "--force", "--out-dir", str(output_directory)]
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert eve_path.read_bytes() != b"keep-eve"
    assert (output_directory / "ara.wav").is_file()
    assert [post["voice_id"] for post in posts] == ["eve", "ara"]
    assert "already saved" not in captured.out
    assert "2 voices" in captured.out
    assert "86 characters" in captured.out
    assert "Estimated cost: $0.001290" in captured.out


def test_mock_default_folder_leaves_the_real_sample_folder_empty(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    forbid_xai(monkeypatch)
    real_directory = tmp_path / "video-voice-replacer" / "voice-samples"
    mock_directory = tmp_path / "video-voice-replacer" / "mock-voice-samples"

    exit_code = main(["sample-voices", "--mock-voice", "--yes"])

    captured = capsys.readouterr()
    real_wavs = []
    if real_directory.exists():
        real_wavs = list(real_directory.glob("*.wav"))
    assert exit_code == 0
    assert real_wavs == []
    assert (mock_directory / "eve.wav").is_file()
    assert (mock_directory / "ara.wav").is_file()
    assert f"Samples are in {mock_directory}" in captured.out
