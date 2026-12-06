import pytest

from tests.speak_fakes import named_catalog
from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.listed_voice import ListedVoice
from video_voice_replacer.resolve_voice import ResolveVoice


def test_a_custom_name_resolves_to_its_id():
    catalog = named_catalog(
        [("eve", "Eve")],
        [("nlbqfwie", "Jason Narrator")],
    )
    command = ResolveVoice(catalog=catalog, voice_id="Jason Narrator")

    resolved = command.call()

    assert resolved == "nlbqfwie"


def test_a_custom_name_matches_any_case_and_outer_space():
    catalog = named_catalog(
        [("eve", "Eve")],
        [("nlbqfwie", "  Jason Narrator  ")],
    )
    command = ResolveVoice(catalog=catalog, voice_id="  jason narrator  ")

    resolved = command.call()

    assert resolved == "nlbqfwie"


def test_an_id_wins_over_a_custom_name():
    catalog = named_catalog(
        [("eve", "Eve")],
        [("abc123xy", "eve")],
    )
    command = ResolveVoice(catalog=catalog, voice_id="Eve")

    resolved = command.call()

    assert resolved == "Eve"


def test_a_typed_custom_id_keeps_its_letters():
    catalog = named_catalog(
        [("eve", "Eve")],
        [("nlbqfwie", "Jason Narrator")],
    )
    command = ResolveVoice(catalog=catalog, voice_id="NLBQFWIE")

    resolved = command.call()

    assert resolved == "NLBQFWIE"


def test_two_custom_voices_with_one_name_fail():
    catalog = named_catalog(
        [("eve", "Eve")],
        [("abc123xy", "Jason Narrator"), ("nlbqfwie", "jason narrator")],
    )
    command = ResolveVoice(catalog=catalog, voice_id="Jason Narrator")

    with pytest.raises(SpeechFailed) as caught:
        command.call()

    assert str(caught.value) == (
        "More than one custom voice is named Jason Narrator: "
        "abc123xy, nlbqfwie. Use the id instead."
    )


def test_an_unknown_name_still_fails():
    catalog = named_catalog([("eve", "Eve")], [("nlbqfwie", "Jason Narrator")])
    command = ResolveVoice(catalog=catalog, voice_id="nope")

    with pytest.raises(SpeechFailed) as caught:
        command.call()

    assert str(caught.value) == (
        "Unknown voice: nope. "
        "Run video-voice-replacer voices to see the choices."
    )


def test_a_builtin_name_that_is_not_an_id_is_unknown():
    catalog = named_catalog([("rex", "Warm Voice")], [])
    command = ResolveVoice(catalog=catalog, voice_id="Warm Voice")

    with pytest.raises(SpeechFailed, match="Unknown voice: Warm Voice"):
        command.call()


def test_a_failed_list_returns_the_typed_value():
    catalog = _OfflineCatalog()
    command = ResolveVoice(catalog=catalog, voice_id="Jason Narrator")

    resolved = command.call()

    assert resolved == "Jason Narrator"


class _OfflineCatalog:
    def list_voices(self):
        voice = ListedVoice(voice_id="eve", name="Eve")
        return [voice]

    def list_custom_voices(self):
        raise SpeechFailed("Could not list xAI voices (500).")
