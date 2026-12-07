from video_voice_replacer.select_releases_since import SelectReleasesSince


def _release(*, tag, prerelease, published_at):
    return {
        "tagName": tag,
        "isPrerelease": prerelease,
        "publishedAt": published_at,
    }


def _releases():
    return [
        _release(tag="v0.2.0", prerelease=True, published_at="2026-02-01T00:00:00Z"),
        _release(tag="v0.3.0", prerelease=False, published_at="2026-03-01T00:00:00Z"),
        _release(tag="v0.4.0", prerelease=True, published_at="2026-04-01T00:00:00Z"),
        _release(tag="v0.5.0", prerelease=True, published_at="2026-05-01T00:00:00Z"),
        _release(tag="v1.2.3", prerelease=True, published_at="2026-05-02T00:00:00Z"),
        _release(tag="v0.1.0", prerelease=False, published_at="2026-01-01T00:00:00Z"),
    ]


def test_pre_releases_after_the_latest_full_release_are_kept_in_order():
    previous_tag, versions = SelectReleasesSince(
        releases=_releases(),
        current_version="0.5.0",
    ).call()
    assert previous_tag == "v0.3.0"
    assert versions == ["0.4.0", "0.5.0"]


def test_a_version_that_is_not_published_yet_is_included():
    previous_tag, versions = SelectReleasesSince(
        releases=_releases(),
        current_version="0.6.0",
    ).call()
    assert previous_tag == "v0.3.0"
    assert versions == ["0.4.0", "0.5.0", "0.6.0"]


def test_with_no_full_release_every_pre_release_is_included():
    releases = [
        _release(tag="v0.4.0", prerelease=True, published_at="2026-04-01T00:00:00Z"),
        _release(tag="v0.5.0", prerelease=True, published_at="2026-05-01T00:00:00Z"),
    ]
    previous_tag, versions = SelectReleasesSince(
        releases=releases,
        current_version="0.5.0",
    ).call()
    assert previous_tag is None
    assert versions == ["0.4.0", "0.5.0"]


def test_a_pre_release_at_the_same_time_as_the_full_release_is_left_out():
    releases = [
        _release(tag="v0.3.0", prerelease=False, published_at="2026-03-01T00:00:00Z"),
        _release(tag="v0.4.0", prerelease=True, published_at="2026-03-01T00:00:00Z"),
        _release(tag="v0.5.0", prerelease=True, published_at="2026-05-01T00:00:00Z"),
    ]
    previous_tag, versions = SelectReleasesSince(
        releases=releases,
        current_version="0.5.0",
    ).call()
    assert previous_tag == "v0.3.0"
    assert versions == ["0.5.0"]
