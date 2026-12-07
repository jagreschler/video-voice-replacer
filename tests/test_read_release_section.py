from video_voice_replacer.read_release_section import ReadReleaseSection


def test_section_is_the_text_until_the_next_heading():
    body = "\n".join(
        [
            "# Summary",
            "Leave this out.",
            "## What this does and why",
            "The voice stays in sync.",
            "",
            "The background stays put.",
            "### Risk",
            "Leave this out too.",
        ]
    )
    section = ReadReleaseSection(body=body).call()
    assert "The voice stays in sync." in section
    assert "The background stays put." in section
    assert "Leave this out." not in section
    assert "Leave this out too." not in section


def test_any_heading_level_can_open_and_close_the_section():
    body = "\n".join(
        [
            "### What this does and why",
            "One paragraph.",
            "# Next",
            "After.",
        ]
    )
    section = ReadReleaseSection(body=body).call()
    assert section == "One paragraph."


def test_missing_heading_has_no_section():
    body = "What this does and why\n\nThis line is not under a heading."
    section = ReadReleaseSection(body=body).call()
    assert section is None


def test_empty_section_has_no_text():
    body = "## What this does and why\n\n## Next\nMore."
    section = ReadReleaseSection(body=body).call()
    assert section is None


def test_missing_body_has_no_section():
    section = ReadReleaseSection(body=None).call()
    assert section is None
