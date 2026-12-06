from tests.voice_sample_server import custom_http_error, install_catalog_api
from video_voice_replacer.cli import main


def test_voices_prints_custom_voices_in_their_own_group(monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    install_catalog_api(
        monkeypatch,
        voices=[
            {"voice_id": "eve", "name": "Eve"},
            {"voice_id": "ara", "name": "Ara"},
        ],
        custom_voices=[
            {
                "voice_id": "nlbqfwie",
                "name": "Friendly Narrator",
                "tone": "warm",
            }
        ],
    )

    exit_code = main(["voices"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out == (
        "eve  Eve\n"
        "ara  Ara\n"
        "\n"
        "Custom voices\n"
        "nlbqfwie  Friendly Narrator\n"
    )
    assert captured.err == ""
    assert "Continue?" not in captured.out
    assert "Estimated cost" not in captured.out


def test_voices_still_prints_builtins_when_the_custom_list_fails(
    monkeypatch, capsys
):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    install_catalog_api(
        monkeypatch,
        voices=[{"voice_id": "eve", "name": "Eve"}],
        custom_error=custom_http_error(500, b'{"message": "try again"}'),
    )

    exit_code = main(["voices"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out == (
        "eve  Eve\n"
        "Custom voices could not be loaded.\n"
    )
    assert "Custom voices\n" not in captured.out
    assert "Traceback" not in captured.out
    assert "Traceback" not in captured.err
    assert "rejected the API key" not in captured.err


def test_voices_prints_nothing_extra_when_there_are_no_custom_voices(
    monkeypatch, capsys
):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    install_catalog_api(
        monkeypatch,
        voices=[{"voice_id": "eve", "name": "Eve"}],
        custom_voices=[],
    )

    exit_code = main(["voices"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out == "eve  Eve\n"
    assert "Custom voices" not in captured.out
    assert captured.err == ""
