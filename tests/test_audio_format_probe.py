from tests.sample_videos import write_tone
from video_voice_replacer.audio_format_probe import AudioFormatProbe


def test_call_reads_a_stereo_background(tmp_path):
    background_path = tmp_path / "background.wav"
    write_tone(
        background_path,
        frequency=200,
        seconds=0.2,
        sample_rate=48000,
        channel_count=2,
        codec="pcm_f32le",
    )
    probe = AudioFormatProbe(audio_path=background_path)

    background_format = probe.call()

    assert background_format.sample_rate == "48000"
    assert background_format.channel_layout == "stereo"


def test_call_reads_a_mono_background(tmp_path):
    background_path = tmp_path / "background.wav"
    write_tone(
        background_path,
        frequency=200,
        seconds=0.2,
        sample_rate=16000,
        channel_count=1,
    )
    probe = AudioFormatProbe(audio_path=background_path)

    background_format = probe.call()

    assert background_format.sample_rate == "16000"
    assert background_format.channel_layout == "mono"


def test_call_keeps_a_named_surround_layout(tmp_path):
    background_path = tmp_path / "background.wav"
    write_tone(
        background_path,
        frequency=200,
        seconds=0.2,
        sample_rate=48000,
        channel_count=6,
    )
    probe = AudioFormatProbe(audio_path=background_path)

    background_format = probe.call()

    assert background_format.sample_rate == "48000"
    assert background_format.channel_layout == "5.1"
