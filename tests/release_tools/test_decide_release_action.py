from release_tools.decide_release_action import DecideReleaseAction
from release_tools.decide_release_action import main


def test_a_missing_release_is_created():
    action = DecideReleaseAction(exists=False, prerelease=False).call()
    assert action == "create"


def test_a_pre_release_is_edited():
    action = DecideReleaseAction(exists=True, prerelease=True).call()
    assert action == "edit"


def test_a_full_release_is_left_alone():
    action = DecideReleaseAction(exists=True, prerelease=False).call()
    assert action == "skip"


def test_missing_flag_prints_create(capsys):
    exit_code = main(["--missing"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out.strip() == "create"


def test_a_pre_release_file_prints_edit(tmp_path, capsys):
    path = tmp_path / "release.json"
    path.write_text('{"isPrerelease": true}\n', encoding="utf-8")
    exit_code = main(["--release", str(path)])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out.strip() == "edit"


def test_a_full_release_file_prints_skip(tmp_path, capsys):
    path = tmp_path / "release.json"
    path.write_text('{"isPrerelease": false}\n', encoding="utf-8")
    exit_code = main(["--release", str(path)])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out.strip() == "skip"
