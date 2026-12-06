from video_voice_replacer.audio_format import AudioFormat
from video_voice_replacer.build_original_voice_mix import ORIGINAL_VOICE_VOLUME
from video_voice_replacer.build_replace_audio_command import BuildReplaceAudioCommand


def test_call_leaves_out_the_original_when_the_flag_is_omitted():
    without_flag = BuildReplaceAudioCommand(
        video_path="input.mp4",
        audio_path="new-voice.wav",
        output_path="output.mp4",
    )
    with_empty_flag = BuildReplaceAudioCommand(
        video_path="input.mp4",
        audio_path="new-voice.wav",
        output_path="output.mp4",
        original_path=None,
    )

    arguments = without_flag.call()
    argument_text = " ".join(arguments)

    assert with_empty_flag.call() == arguments
    assert "voice.wav" not in arguments
    assert "amix" not in argument_text
    assert "volume=" not in argument_text


def test_call_keeps_the_background_mix_when_the_original_is_omitted():
    background_format = AudioFormat(sample_rate="44100", channel_layout="mono")
    without_flag = BuildReplaceAudioCommand(
        video_path="input.mp4",
        audio_path="new-voice.wav",
        output_path="output.mp4",
        background_path="background.wav",
        background_format=background_format,
    )
    with_empty_flag = BuildReplaceAudioCommand(
        video_path="input.mp4",
        audio_path="new-voice.wav",
        output_path="output.mp4",
        background_path="background.wav",
        background_format=background_format,
        original_path=None,
    )

    arguments = without_flag.call()
    filter_index = arguments.index("-filter_complex")
    filter_graph = arguments[filter_index + 1]

    assert with_empty_flag.call() == arguments
    assert "inputs=2" in filter_graph
    assert "volume=" not in filter_graph
    assert "voice.wav" not in arguments


def test_call_mixes_the_original_voice_at_half_volume():
    command = BuildReplaceAudioCommand(
        video_path="input.mp4",
        audio_path="new-voice.wav",
        output_path="output.mp4",
        original_path="voice.wav",
    )

    arguments = command.call()
    filter_index = arguments.index("-filter_complex")
    filter_graph = arguments[filter_index + 1]

    assert ORIGINAL_VOICE_VOLUME == 0.5
    assert "voice.wav" in arguments
    assert "amix" in filter_graph
    assert "duration=first" in filter_graph
    assert "duration=longest" not in filter_graph
    assert "[1:a][original]amix" in filter_graph
    assert f"volume={ORIGINAL_VOICE_VOLUME}" in filter_graph
    assert "[2:a]volume=" in filter_graph
    assert "[1:a]volume=" not in filter_graph


def test_call_mixes_the_original_with_the_background():
    background_format = AudioFormat(sample_rate="48000", channel_layout="stereo")
    command = BuildReplaceAudioCommand(
        video_path="input.mp4",
        audio_path="new-voice.wav",
        output_path="output.mp4",
        background_path="background.wav",
        background_format=background_format,
        original_path="voice.wav",
    )

    arguments = command.call()
    filter_index = arguments.index("-filter_complex")
    filter_graph = arguments[filter_index + 1]

    assert "voice.wav" in arguments
    assert "background.wav" in arguments
    assert "amix" in filter_graph
    assert "inputs=3" in filter_graph
    assert "duration=first" in filter_graph
    assert "duration=longest" not in filter_graph
    assert "[2:a][voice][original]amix" in filter_graph
    assert "normalize=0" in filter_graph
    assert f"volume={ORIGINAL_VOICE_VOLUME}" in filter_graph
    assert "[3:a]volume=" in filter_graph
