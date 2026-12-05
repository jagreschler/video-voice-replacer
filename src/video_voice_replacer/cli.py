import argparse
import os
import sys

from video_voice_replacer.build_speech_client import BuildSpeechClient
from video_voice_replacer.cost_prompt import (
    accept_free_speech,
    accept_speech_cost,
    confirm_speech_cost,
)
from video_voice_replacer.errors import (
    AudioUnreadable,
    MissingFfmpeg,
    NoAudioTrack,
    SpeechFailed,
    TranscriptionFailed,
    TranscriptUnreadable,
    VideoUnreadable,
)
from video_voice_replacer.events import EventBus
from video_voice_replacer.extract_audio import ExtractAudio
from video_voice_replacer.speak_transcript import SpeakTranscript
from video_voice_replacer.transcribe_speech import TranscribeSpeech
from video_voice_replacer.transcript_file import read_transcript
from video_voice_replacer.whisper_transcriber import WhisperTranscriber
from video_voice_replacer.wav_timeline import format_line_shift


def main(arguments=None, *, build_speech_client=None):
    parser = _build_parser()
    parsed = parser.parse_args(arguments)
    parsed.build_speech_client = build_speech_client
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
    speak_parser = subparsers.add_parser(
        "speak",
        help="Turn a transcript into a new voice WAV.",
    )
    speak_parser.add_argument("transcript_path")
    speak_parser.add_argument("output_path")
    speak_parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip the cost question.",
    )
    speak_parser.add_argument(
        "--mock-voice",
        action="store_true",
        help="Use a free local voice instead of xAI.",
    )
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


def _run_speak_transcript(parsed):
    speech_client = _speech_client(parsed)
    if speech_client is None:
        return 1
    event_bus = EventBus()
    if parsed.mock_voice:
        print("Free dry run. No speech is sent to xAI.")
        confirmer = accept_free_speech
    elif parsed.yes:
        confirmer = accept_speech_cost
    else:
        confirmer = confirm_speech_cost
    command = SpeakTranscript(
        transcript_path=parsed.transcript_path,
        output_path=parsed.output_path,
        event_bus=event_bus,
        speech_client=speech_client,
        confirmer=confirmer,
    )
    try:
        timeline = command.call()
    except TranscriptUnreadable as error:
        print(error, file=sys.stderr)
        return 1
    except SpeechFailed as error:
        print(error, file=sys.stderr)
        return 1
    if timeline is None:
        print("Cancelled.")
    else:
        for shift in timeline.shifts:
            print(format_line_shift(shift))
    return 0


def _speech_client(parsed):
    factory = parsed.build_speech_client
    if factory is None:
        api_key = None
        if not parsed.mock_voice:
            api_key = _read_xai_api_key()
        factory = BuildSpeechClient(mock_voice=parsed.mock_voice, api_key=api_key)
    try:
        speech_client = factory.call()
    except SpeechFailed as error:
        print(error, file=sys.stderr)
        return None
    return speech_client


def _read_xai_api_key():
    api_key = os.environ.get("XAI_API_KEY")
    if api_key is None:
        return None
    stripped = api_key.strip()
    if stripped == "":
        return None
    return stripped


COMMAND_RUNNERS = {
    "extract-audio": _run_extract_audio,
    "transcribe": _run_transcribe_speech,
    "edit": _run_edit_transcript,
    "speak": _run_speak_transcript,
}
