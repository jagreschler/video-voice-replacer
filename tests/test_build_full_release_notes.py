from video_voice_replacer.build_full_release_notes import BuildFullReleaseNotes


def test_each_version_is_one_line_under_the_previous_release():
    notes = BuildFullReleaseNotes(
        previous_tag="v0.3.0",
        changes=[
            {
                "version": "0.4.0",
                "title": "Fit each line",
                "url": "https://github.com/acme/widget/pull/4",
            },
            {
                "version": "0.5.0",
                "title": "Match loudness",
                "url": "https://github.com/acme/widget/pull/5",
            },
        ],
    ).call()
    lines = [line for line in notes.splitlines() if line.startswith("- ")]
    assert notes.splitlines()[0] == "Changes since v0.3.0"
    assert len(lines) == 2
    assert "0.4.0" in lines[0]
    assert "Fit each line" in lines[0]
    assert "https://github.com/acme/widget/pull/4" in lines[0]
    assert "0.5.0" in lines[1]
    assert "Match loudness" in lines[1]
    assert "https://github.com/acme/widget/pull/5" in lines[1]
    assert "0.2.0" not in notes


def test_heading_names_the_start_when_there_is_no_earlier_release():
    notes = BuildFullReleaseNotes(previous_tag=None, changes=[]).call()
    assert notes.splitlines()[0] == "Changes since the start"
