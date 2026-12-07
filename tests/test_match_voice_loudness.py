import re

from tests.loudness_clips import (
    integrated_loudness,
    replace_audio,
    tone_and_video,
    write_level_tone,
    write_silent_video,
    write_video_with_tone,
)
from video_voice_replacer.cli import main
from video_voice_replacer.events import EVENT_LOUDNESS_MATCHED, EventBus
from video_voice_replacer.match_voice_loudness import MAX_VOICE_GAIN_DB
from video_voice_replacer.replace_video_audio import ReplaceVideoAudio


def test_new_voice_lands_within_one_lu_of_the_reference(tmp_path, capsys):
    video_path, voice_path, output_path = tone_and_video(tmp_path, "-16dB", "-26dB")
    reference = integrated_loudness(video_path)

    exit_code = replace_audio(video_path, voice_path, output_path)

    captured = capsys.readouterr()
    result = integrated_loudness(output_path)
    reported = re.search(r"\(([+-]\d+\.\d) dB\)", captured.out)
    assert exit_code == 0
    assert abs(result - reference) < 1
    assert reported is not None
    assert float(reported.group(1)) > 0
    assert captured.out == (
        f"Matched voice loudness ({reported.group(1)} dB).\n"
    )


def test_gain_is_clamped(tmp_path):
    video_path, voice_path, output_path = tone_and_video(tmp_path, "-10dB", "-40dB")
    before = integrated_loudness(voice_path)
    events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_LOUDNESS_MATCHED, events.append)
    command = ReplaceVideoAudio(
        video_path=video_path,
        audio_path=voice_path,
        output_path=output_path,
        event_bus=event_bus,
    )

    command.call()

    after = integrated_loudness(output_path)
    reference = integrated_loudness(video_path)
    assert events[0]["gain_db"] == MAX_VOICE_GAIN_DB
    assert abs((after - before) - MAX_VOICE_GAIN_DB) < 1
    assert reference - after > 5


def test_a_silent_reference_skips_the_change(tmp_path, capsys):
    voice_path = tmp_path / "voice.wav"
    video_path = tmp_path / "silent.mp4"
    output_path = tmp_path / "out.mp4"
    write_level_tone(voice_path, "-20dB")
    write_silent_video(video_path)
    before = integrated_loudness(voice_path)

    exit_code = replace_audio(video_path, voice_path, output_path)

    captured = capsys.readouterr()
    after = integrated_loudness(output_path)
    assert exit_code == 0
    assert abs(after - before) < 1
    assert "unchanged" in captured.out
    assert "Matched voice loudness" not in captured.out


def test_a_failed_measurement_skips_the_change(silent_video, tmp_path, capsys):
    voice_path = tmp_path / "voice.wav"
    output_path = tmp_path / "out.mp4"
    write_level_tone(voice_path, "-20dB")
    before = integrated_loudness(voice_path)

    exit_code = replace_audio(silent_video, voice_path, output_path)

    captured = capsys.readouterr()
    after = integrated_loudness(output_path)
    assert exit_code == 0
    assert abs(after - before) < 1
    assert "unchanged" in captured.out
    assert "Matched voice loudness" not in captured.out


def test_no_match_loudness_keeps_the_gap(tmp_path, capsys):
    video_path, voice_path, output_path = tone_and_video(tmp_path, "-16dB", "-26dB")
    reference = integrated_loudness(video_path)

    exit_code = main(
        [
            "replace-audio",
            str(video_path),
            str(voice_path),
            "-o",
            str(output_path),
            "--no-match-loudness",
        ]
    )

    captured = capsys.readouterr()
    result = integrated_loudness(output_path)
    assert exit_code == 0
    assert reference - result > 5
    assert "Matched voice loudness" not in captured.out
    assert "unchanged" not in captured.out


def test_separated_vocals_set_the_gain(tmp_path):
    video_tone = tmp_path / "video.wav"
    original_path = tmp_path / "original.wav"
    voice_path = tmp_path / "voice.wav"
    video_path = tmp_path / "in.mp4"
    output_path = tmp_path / "out.mp4"
    write_level_tone(video_tone, "-30dB")
    write_level_tone(original_path, "-16dB")
    write_level_tone(voice_path, "-26dB")
    write_video_with_tone(video_path, video_tone)
    events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_LOUDNESS_MATCHED, events.append)
    command = ReplaceVideoAudio(
        video_path=video_path,
        audio_path=voice_path,
        output_path=output_path,
        original_path=original_path,
        event_bus=event_bus,
    )

    command.call()

    gain_db = events[0]["gain_db"]
    original_gain = round(
        integrated_loudness(original_path) - integrated_loudness(voice_path),
        1,
    )
    video_gain = round(
        integrated_loudness(video_path) - integrated_loudness(voice_path),
        1,
    )
    assert abs(gain_db - original_gain) < 0.05
    assert abs(gain_db - video_gain) > 5
