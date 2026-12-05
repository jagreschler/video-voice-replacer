import argparse
import sys

from video_voice_replacer.errors import (
    AudioUnreadable,
    MissingFfmpeg,
    NoAudioTrack,
    TranscriptionFailed,
    TranscriptUnreadable,
    VideoUnreadable,
)
from video_voice_replacer.events import EventBus
from video_voice_replacer.extract_audio import ExtractAudio
from video_voice_replacer.transcribe_speech import TranscribeSpeech
from video_voice_replacer.transcript_file import read_transcript
from video_voice_replacer.whisper_transcriber import WhisperTranscriber


def main(arguments=None):
    parser = _build_parser()
    parsed = parser.parse_args(arguments)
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
    return parser


def _run_extract_audio(parsed):
    event_bus = EventBus()
    command = ExtractAudio(
        video_path=parsed.video_path,
        output_path=parsed.output_path,
        event_bus=event_bus,
    )
    try:
        command.call()
    except (MissingFfmpeg, NoAudioTrack, VideoUnreadable) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def _run_transcribe_speech(parsed):
    event_bus = EventBus()
    transcriber = WhisperTranscriber()
    command = TranscribeSpeech(
        audio_path=parsed.audio_path,
        output_path=parsed.output_path,
        event_bus=event_bus,
        transcriber=transcriber,
    )
    try:
        command.call()
    except (AudioUnreadable, TranscriptionFailed) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def _run_edit_transcript(parsed):
    event_bus = EventBus()
    try:
        segments = read_transcript(parsed.transcript_path)
    except TranscriptUnreadable as error:
        print(error, file=sys.stderr)
        return 1
    from video_voice_replacer.transcript_editor import TranscriptEditor

    editor = TranscriptEditor(
        segments=segments,
        output_path=parsed.transcript_path,
        event_bus=event_bus,
    )
    editor.show()
    return 0


COMMAND_RUNNERS = {
    "extract-audio": _run_extract_audio,
    "transcribe": _run_transcribe_speech,
    "edit": _run_edit_transcript,
}
