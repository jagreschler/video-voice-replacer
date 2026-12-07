import pytest

from video_voice_replacer.read_project_version import ReadProjectVersion


def test_reads_the_project_version():
    text = '[project]\nname = "video-voice-replacer"\nversion = "0.12.0"\n'
    version = ReadProjectVersion(text=text).call()
    assert version == "0.12.0"


def test_rejects_a_project_file_with_no_version():
    text = '[project]\nname = "video-voice-replacer"\n'
    with pytest.raises(ValueError):
        ReadProjectVersion(text=text).call()
