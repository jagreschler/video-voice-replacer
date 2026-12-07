from video_voice_replacer.read_merge_pull_request import ReadMergePullRequest
from video_voice_replacer.read_merge_pull_request import main


def test_merge_subject_yields_the_pull_request_number():
    subject = "Merge pull request #53 from jagreschler/DUN-gitflow-doc"
    number = ReadMergePullRequest(subject=subject).call()
    assert number == 53


def test_other_subjects_are_not_merged_pull_requests():
    subjects = [
        "Add the Gitflow reference.",
        "Fix doors (#62)",
        "merge pull request #4 from someone/branch",
        " Merge pull request #4 from someone/branch",
        "Merge pull request #12from someone/branch",
    ]
    for subject in subjects:
        number = ReadMergePullRequest(subject=subject).call()
        assert number is None


def test_main_prints_the_number_and_tag(capsys):
    subject = "Merge pull request #12 from owner/branch"
    exit_code = main(["--subject", subject])
    captured = capsys.readouterr()
    lines = captured.out.splitlines()
    assert exit_code == 0
    assert "NUMBER=12" in lines
    assert "TAG=v0.12.0" in lines


def test_main_prints_nothing_for_an_ordinary_commit(capsys):
    exit_code = main(["--subject", "Keep the background"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out == ""
