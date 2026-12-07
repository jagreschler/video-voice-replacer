import argparse

from video_voice_replacer.sample_voices import DEFAULT_SAMPLE_TEXT
from video_voice_replacer.xai_speech_client import XAI_TTS_VOICE_ID


def build_parser():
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
        help="List built-in xAI voices and custom voices.",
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
    speak_parser.add_argument(
        "--no-fit-timing",
        action="store_true",
        help="Keep each line's spoken length instead of fitting it to the transcript.",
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
    replace_parser.add_argument(
        "--with-original",
        dest="original_path",
        help="Also mix in the original voice, quietly, to check sync.",
    )
    replace_parser.add_argument(
        "--loudness-reference",
        dest="loudness_reference_path",
        help="Match the new voice to this file, without mixing it in.",
    )
    replace_parser.add_argument(
        "--no-match-loudness",
        action="store_true",
        help="Leave the new voice at its own loudness.",
    )
    return parser
