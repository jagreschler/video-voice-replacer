import pytest

from video_voice_replacer.check_pull_request_version import CheckPullRequestVersion
from video_voice_replacer.check_pull_request_version import main
from video_voice_replacer.project_version_mismatch import ProjectVersionMismatch


def test_matching_version_is_accepted():
    CheckPullRequestVersion(version="0.22.0", pull_request_number=22).call()


def test_a_different_version_names_the_one_to_set():
    command = CheckPullRequestVersion(version="0.1.0", pull_request_number=22)
    with pytest.raises(ProjectVersionMismatch) as error:
        command.call()
    assert str(error.value) == "Set version in pyproject.toml to 0.22.0"


def test_cli_fails_and_prints_the_version_to_set(tmp_path, monkeypatch, capsys):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nversion = "0.1.0"\n', encoding="utf-8")
    monkeypatch.setenv("PR_NUMBER", "22")
    monkeypatch.setenv("PYPROJECT", str(pyproject))
    exit_code = main()
    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.err.strip() == "Set version in pyproject.toml to 0.22.0"


def test_cli_passes_when_the_version_matches(tmp_path, monkeypatch, capsys):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nversion = "0.22.0"\n', encoding="utf-8")
    monkeypatch.setenv("PR_NUMBER", "22")
    monkeypatch.setenv("PYPROJECT", str(pyproject))
    exit_code = main()
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.err == ""
