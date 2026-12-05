import sys

from video_voice_replacer.errors import AudioUnreadable, TranscriptionFailed
from video_voice_replacer.events import EventBus
from video_voice_replacer.transcribe_speech import TranscribeSpeech
from video_voice_replacer.whisper_transcriber import WhisperTranscriber


def run_transcribe(parsed):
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
