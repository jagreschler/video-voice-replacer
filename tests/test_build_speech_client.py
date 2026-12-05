import pytest

from video_voice_replacer.build_speech_client import BuildSpeechClient
from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.mock_speech_client import MockSpeechClient


def test_mock_mode_synthesizes_without_a_key():
    command = BuildSpeechClient(mock_voice=True, api_key=None)

    client = command.call()

    wav_bytes = client.synthesize("hello")
    assert isinstance(client, MockSpeechClient)
    assert client.texts == ["hello"]
    assert len(wav_bytes) > 0


def test_real_mode_without_a_key_fails():
    command = BuildSpeechClient(mock_voice=False, api_key=None)

    with pytest.raises(SpeechFailed, match="XAI_API_KEY"):
        command.call()


def test_real_mode_with_a_blank_key_fails():
    command = BuildSpeechClient(mock_voice=False, api_key="   ")

    with pytest.raises(SpeechFailed, match="XAI_API_KEY"):
        command.call()
