from tests.speak_fakes import named_catalog
from tests.write_hello import write_hello
from video_voice_replacer.cli import main
from video_voice_replacer.mock_speech_client import MockSpeechClient


def test_speak_sends_the_id_for_a_custom_name(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path, output_path = write_hello(tmp_path)
    catalog = named_catalog(
        [("eve", "Eve")],
        [("nlbqfwie", "Jason Narrator")],
    )
    client = _RecordingClient()

    exit_code = main(
        [
            "speak",
            str(transcript_path),
            str(output_path),
            "--yes",
            "--voice",
            "Jason Narrator",
        ],
        build_speech_client=_Factory(client),
        voice_catalog=catalog,
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert client.voice_ids == ["nlbqfwie"]
    assert "Voice: Jason Narrator (nlbqfwie)" in captured.out
    assert "Unknown voice" not in captured.err
    assert output_path.is_file()


def test_speak_rejects_a_shared_custom_name_before_the_cost(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path, output_path = write_hello(tmp_path)
    catalog = named_catalog(
        [("eve", "Eve")],
        [("abc123xy", "Jason Narrator"), ("nlbqfwie", "Jason Narrator")],
    )
    client = _RecordingClient()

    exit_code = main(
        [
            "speak",
            str(transcript_path),
            str(output_path),
            "--voice",
            "Jason Narrator",
        ],
        build_speech_client=_Factory(client),
        voice_catalog=catalog,
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert client.voice_ids == []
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
    catalog = named_catalog(
        [("eve", "Eve")],
        [("nlbqfwie", "Jason Narrator")],
    )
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
    assert client.voice_ids == ["nlbqfwie"]
    assert "Voice: nlbqfwie" in captured.out
    assert "Jason Narrator" not in captured.out
    assert output_path.is_file()


class _RecordingClient:
    def __init__(self):
        self.voice_ids = []

    def synthesize(self, text):
        self.voice_ids.append(self.voice_id)
        wav_bytes = MockSpeechClient().synthesize(text)
        return wav_bytes


class _Factory:
    def __init__(self, client):
        self.client = client

    def call(self):
        return self.client
