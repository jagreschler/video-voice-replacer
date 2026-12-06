import sys

from video_voice_replacer.cli_parser import build_parser
from video_voice_replacer.edit_command import run_edit
from video_voice_replacer.extract_audio_command import run_extract_audio
from video_voice_replacer.list_voices_command import run_list_voices
from video_voice_replacer.replace_audio_command import run_replace_audio
from video_voice_replacer.sample_voices_command import run_sample_voices
from video_voice_replacer.separate_voice_command import run_separate_voice
from video_voice_replacer.speak_command import run_speak
from video_voice_replacer.transcribe_command import run_transcribe


def main(arguments=None, *, build_speech_client=None, voice_catalog=None):
    parser = build_parser()
    parsed = parser.parse_args(arguments)
    if parsed.command_name == "speak":
        return run_speak(parsed, build_speech_client, voice_catalog)
    runner = COMMAND_RUNNERS[parsed.command_name]
    return runner(parsed)


def console_main():
    exit_code = main()
    sys.exit(exit_code)


COMMAND_RUNNERS = {
    "extract-audio": run_extract_audio,
    "transcribe": run_transcribe,
    "edit": run_edit,
    "voices": run_list_voices,
    "sample-voices": run_sample_voices,
    "separate-voice": run_separate_voice,
    "replace-audio": run_replace_audio,
}
