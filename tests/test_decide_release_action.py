from video_voice_replacer.decide_release_action import DecideReleaseAction


def test_a_missing_release_is_created():
    action = DecideReleaseAction(exists=False, prerelease=False).call()
    assert action == "create"


def test_a_pre_release_is_edited():
    action = DecideReleaseAction(exists=True, prerelease=True).call()
    assert action == "edit"


def test_a_full_release_is_left_alone():
    action = DecideReleaseAction(exists=True, prerelease=False).call()
    assert action == "skip"
