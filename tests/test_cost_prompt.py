from video_voice_replacer.cost_prompt import confirm_speech_cost


def test_confirm_speech_cost_accepts_only_yes(monkeypatch, capsys):
    answers = iter(["y", "yes", "YES", "no", "", "maybe"])
    monkeypatch.setattr("builtins.input", lambda: next(answers))

    assert confirm_speech_cost(voice_label="eve", character_count=8, estimated_dollars=0.00012) is True
    assert confirm_speech_cost(voice_label="eve", character_count=8, estimated_dollars=0.00012) is True
    assert confirm_speech_cost(voice_label="eve", character_count=8, estimated_dollars=0.00012) is True
    assert confirm_speech_cost(voice_label="eve", character_count=8, estimated_dollars=0.00012) is False
    assert confirm_speech_cost(voice_label="eve", character_count=8, estimated_dollars=0.00012) is False
    assert confirm_speech_cost(voice_label="eve", character_count=8, estimated_dollars=0.00012) is False

    captured = capsys.readouterr()
    assert "Voice: eve" in captured.out
    assert "8 characters" in captured.out
    assert "Estimated cost: $0.000120" in captured.out
    assert "Continue? [y/N]" in captured.out
