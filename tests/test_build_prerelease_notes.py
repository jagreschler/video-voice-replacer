from video_voice_replacer.build_prerelease_notes import BuildPreReleaseNotes


def _notes(*, body, title):
    return BuildPreReleaseNotes(
        body=body,
        title=title,
        pull_request_number=15,
        repository="acme/widget",
    ).call()


def test_notes_use_the_section_and_link_the_pull_request():
    body = "\n".join(
        [
            "## What this does and why",
            "Clips land on their slots.",
            "## How",
            "Speed changes, pitch does not.",
        ]
    )
    notes = _notes(body=body, title="Fit each line")
    lines = notes.strip().splitlines()
    assert "Clips land on their slots." in notes
    assert "Speed changes, pitch does not." not in notes
    assert "Fit each line" not in notes
    assert lines[-1] == "https://github.com/acme/widget/pull/15"


def test_missing_section_uses_the_title_and_the_link():
    body = "## Summary\nA long writeup that is not the section."
    notes = _notes(body=body, title="Fit each line")
    lines = notes.strip().splitlines()
    assert "Fit each line" in notes
    assert "A long writeup that is not the section." not in notes
    assert lines[-1] == "https://github.com/acme/widget/pull/15"


def test_blank_section_uses_the_title():
    body = "## What this does and why\n\n## Next\nDetails."
    notes = _notes(body=body, title="Fit each line")
    assert "Fit each line" in notes
    assert "Details." not in notes
