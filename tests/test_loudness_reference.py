import subprocess

from tests.loudness_clips import (
    integrated_loudness,
    tone_and_video,
    write_level_tone,
)
from tests.sample_videos import run_ffmpeg
from video_voice_replacer.apply_voice_gain import ApplyVoiceGain
from video_voice_replacer.cli import main
from video_voice_replacer.match_voice_loudness import MAX_VOICE_GAIN_DB


def test_missing_loudness_reference_exits_before_ffmpeg(
    talking_video, speech_audio, tmp_path, monkeypatch, capsys
):
    reference_path = tmp_path / "missing-voice.wav"
    output_path = tmp_path / "out.mp4"

    def refuse(*args, **kwargs):
        raise AssertionError("ffmpeg ran")

    monkeypatch.setattr(subprocess, "run", refuse)

    exit_code = main(
        [
            "replace-audio",
            str(talking_video),
            str(speech_audio),
            "-o",
            str(output_path),
            "--loudness-reference",
            str(reference_path),
        ]
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "This loudness reference file does not exist:" in captured.err
    assert str(reference_path) in captured.err
    assert "Could not measure loudness" not in captured.err
    assert "Could not measure loudness" not in captured.out
    assert not output_path.exists()


def test_loudness_reference_matches_the_quiet_voice_not_the_mix(tmp_path):
    video_path, voice_path, output_path = tone_and_video(
        tmp_path,
        "-10dB",
        "-16dB",
    )
    reference_path = tmp_path / "speaker.wav"
    write_level_tone(reference_path, "-26dB")
    reference = integrated_loudness(reference_path)
    video = integrated_loudness(video_path)

    exit_code = main(
        [
            "replace-audio",
            str(video_path),
            str(voice_path),
            "-o",
            str(output_path),
            "--loudness-reference",
            str(reference_path),
        ]
    )

    result = integrated_loudness(output_path)
    assert exit_code == 0
    assert abs(result - reference) < 1
    assert video - result > 5


def test_max_gain_keeps_the_peak_at_or_below_full_scale(tmp_path):
    source_path = tmp_path / "hot.wav"
    output_path = tmp_path / "gained.wav"
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "aevalsrc=sin(440*2*PI*t):s=48000",
            "-t",
            "2",
            "-c:a",
            "pcm_s16le",
            str(source_path),
        ]
    )
    source_peak = peak_level_db(source_path)
    command = ApplyVoiceGain(
        audio_path=source_path,
        output_path=output_path,
        gain_db=MAX_VOICE_GAIN_DB,
    )

    command.call()

    assert source_peak + MAX_VOICE_GAIN_DB > 0
    assert peak_level_db(output_path) <= 0


def peak_level_db(path):
    completed = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            str(path),
            "-af",
            "astats=measure_overall=Peak_level",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    peaks = []
    marker = "Peak level dB:"
    for line in completed.stderr.splitlines():
        if marker not in line:
            continue
        peaks.append(float(line.split(marker, 1)[1]))
    return max(peaks)
