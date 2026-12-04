import argparse
import sys

from video_voice_replacer.errors import MissingFfmpeg, NoAudioTrack, VideoUnreadable
from video_voice_replacer.events import EventBus
from video_voice_replacer.extract_audio import ExtractAudio


def main(arguments=None):
    parser = _build_parser()
    parsed = parser.parse_args(arguments)
    return _run_extract_audio(parsed.video_path, parsed.output_path)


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
    return parser


def _run_extract_audio(video_path, output_path):
    event_bus = EventBus()
    command = ExtractAudio(
        video_path=video_path,
        output_path=output_path,
        event_bus=event_bus,
    )
    try:
        command.call()
    except (MissingFfmpeg, NoAudioTrack, VideoUnreadable) as error:
        print(error, file=sys.stderr)
        return 1
    return 0
