from video_voice_replacer.audio_format import AudioFormat
from video_voice_replacer.build_replace_audio_command import BuildReplaceAudioCommand


def test_call_uses_the_voice_alone_without_a_background():
    command = BuildReplaceAudioCommand(
        video_path="input.mp4",
        audio_path="voice.wav",
        output_path="output.mp4",
    )

    arguments = command.call()
    argument_text = " ".join(arguments)
    copy_index = arguments.index("-c:v")

    assert "amix" not in argument_text
    assert "input.mp4" in arguments
    assert "voice.wav" in arguments
    assert "output.mp4" in arguments
    assert "1:a:0" in arguments
    assert arguments[copy_index + 1] == "copy"


def test_call_mixes_using_the_background_format():
    background_format = AudioFormat(sample_rate="44100", channel_layout="mono")
    command = BuildReplaceAudioCommand(
        video_path="input.mp4",
        audio_path="new-voice.wav",
        output_path="output.mp4",
        background_path="background.wav",
        background_format=background_format,
    )

    arguments = command.call()
    filter_index = arguments.index("-filter_complex")
    filter_graph = arguments[filter_index + 1]
    copy_index = arguments.index("-c:v")
    audio_index = arguments.index("-c:a")

    assert "normalize=0" in filter_graph
    assert "duration=first" in filter_graph
    assert "dropout_transition=0" in filter_graph
    assert "sample_rates=44100" in filter_graph
    assert "channel_layouts=mono" in filter_graph
    assert "[2:a][voice]" in filter_graph
    assert "background.wav" in arguments
    assert arguments[copy_index + 1] == "copy"
    assert arguments[audio_index + 1] == "aac"
