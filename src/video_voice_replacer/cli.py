import argparse
import sys

from video_voice_replacer.errors import (
    AudioUnreadable,
    MissingFfmpeg,
    NoAudioTrack,
    TranscriptionFailed,
    VideoUnreadable,
)
from video_voice_replacer.events import EventBus
from video_voice_replacer.extract_audio import ExtractAudio
from video_voice_replacer.transcribe_speech import TranscribeSpeech
from video_voice_replacer.whisper_transcriber import WhisperTranscriber


def main(arguments=None):
    parser = _build_parser()
    parsed = parser.parse_args(arguments)
    if parsed.command_name == "extract-audio":
        return _run_extract_audio(parsed.video_path, parsed.output_path)
    return _run_transcribe_speech(parsed.audio_path, parsed.output_path)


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


def _run_transcribe_speech(audio_path, output_path):
    event_bus = EventBus()
    transcriber = WhisperTranscriber()
    command = TranscribeSpeech(
        audio_path=audio_path,
        output_path=output_path,
        event_bus=event_bus,
        transcriber=transcriber,
    )
    try:
        command.call()
    except (AudioUnreadable, TranscriptionFailed) as error:
        print(error, file=sys.stderr)
        return 1
    return 0
