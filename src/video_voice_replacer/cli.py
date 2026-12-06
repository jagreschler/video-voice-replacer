import argparse
import sys

from video_voice_replacer.edit_command import run_edit
from video_voice_replacer.extract_audio_command import run_extract_audio
from video_voice_replacer.list_voices_command import run_list_voices
from video_voice_replacer.replace_audio_command import run_replace_audio
from video_voice_replacer.sample_voices import DEFAULT_SAMPLE_TEXT
from video_voice_replacer.sample_voices_command import run_sample_voices
from video_voice_replacer.separate_voice_command import run_separate_voice
from video_voice_replacer.speak_command import run_speak
from video_voice_replacer.transcribe_command import run_transcribe
from video_voice_replacer.xai_speech_client import XAI_TTS_VOICE_ID


def main(arguments=None, *, build_speech_client=None, voice_catalog=None):
    parser = _build_parser()
    parsed = parser.parse_args(arguments)
    if parsed.command_name == "speak":
        return run_speak(parsed, build_speech_client, voice_catalog)
    runner = COMMAND_RUNNERS[parsed.command_name]
    return runner(parsed)


def console_main():
    exit_code = main()
    sys.exit(exit_code)


def _build_parser():
    parser = argparse.ArgumentParser(
        prog="video-voice-replacer",
        description="Replace the speech in a video with a new AI voice.",
    )
    subparsers = parser.add_subparsers(dest="command_name", required=True)
    extract_parser = subparsers.add_parser(
        "extract-audio",
        help="Copy the video's audio track into a WAV file.",
    )
    extract_parser.add_argument("video_path")
    extract_parser.add_argument("output_path")
    transcribe_parser = subparsers.add_parser(
        "transcribe",
        help="Write a timed transcript of the speech in a WAV file.",
    )
    transcribe_parser.add_argument("audio_path")
    transcribe_parser.add_argument("output_path")
    edit_parser = subparsers.add_parser(
        "edit",
        help="Open a window to fix the words in a transcript.",
    )
    edit_parser.add_argument("transcript_path")
    subparsers.add_parser(
        "voices",
        help="List the built-in xAI voices.",
    )
    sample_parser = subparsers.add_parser(
        "sample-voices",
        help="Save a short WAV of each xAI voice.",
    )
    sample_parser.add_argument(
        "--text",
        dest="sample_text",
        default=DEFAULT_SAMPLE_TEXT,
        help="Sentence each voice speaks.",
    )
    sample_parser.add_argument(
        "--out-dir",
        dest="output_directory",
        default=None,
        help="Folder for the sample WAVs. The default is ~/video-voice-replacer/voice-samples. --mock-voice uses mock-voice-samples.",
    )
    sample_parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip the cost question.",
    )
    sample_parser.add_argument(
        "--force",
        action="store_true",
        help="Save every voice again, even when its sample is already there.",
    )
    sample_parser.add_argument(
        "--mock-voice",
        action="store_true",
        help="Write free local samples instead of calling xAI.",
    )
    speak_parser = subparsers.add_parser(
        "speak",
        help="Turn a transcript into a new voice WAV.",
    )
    speak_parser.add_argument("transcript_path")
    speak_parser.add_argument("output_path")
    speak_parser.add_argument(
        "--voice",
        dest="voice_id",
        default=XAI_TTS_VOICE_ID,
        help=f"xAI voice id to speak with. The default is {XAI_TTS_VOICE_ID}.",
    )
    speak_parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip the cost question.",
    )
    speak_parser.add_argument(
        "--mock-voice",
        action="store_true",
        help="Use a free local voice instead of xAI. Ignores --voice.",
    )
    separate_parser = subparsers.add_parser(
        "separate-voice",
        help="Split a WAV into a voice file and a background file.",
    )
    separate_parser.add_argument("audio_path")
    separate_parser.add_argument(
        "--voice",
        dest="voice_path",
        required=True,
        help="Where to write the voice alone.",
    )
    separate_parser.add_argument(
        "--background",
        dest="background_path",
        required=True,
        help="Where to write everything except the voice.",
    )
    replace_parser = subparsers.add_parser(
        "replace-audio",
        help="Put a new voice WAV into a copy of the video.",
    )
    replace_parser.add_argument("video_path")
    replace_parser.add_argument("audio_path")
    replace_parser.add_argument(
        "-o",
        "--output",
        dest="output_path",
        required=True,
        help="Where to write the new video.",
    )
    replace_parser.add_argument(
        "--background",
        dest="background_path",
        help="Mix this background WAV under the new voice.",
    )
    return parser


COMMAND_RUNNERS = {
    "extract-audio": run_extract_audio,
    "transcribe": run_transcribe,
    "edit": run_edit,
    "voices": run_list_voices,
    "sample-voices": run_sample_voices,
    "separate-voice": run_separate_voice,
    "replace-audio": run_replace_audio,
}
