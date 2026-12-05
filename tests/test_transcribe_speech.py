import json

import pytest

from video_voice_replacer.errors import AudioUnreadable
from video_voice_replacer.events import EVENT_SPEECH_TRANSCRIBED, EventBus
from video_voice_replacer.transcript_segment import TranscriptSegment
from video_voice_replacer.transcribe_speech import TranscribeSpeech


class PreparedTranscriber:
    def __init__(self, segments):
        self.segments = segments
        self.audio_paths = []

    def transcribe(self, audio_path):
        self.audio_paths.append(audio_path)
        return self.segments


class BrokenTranscriber:
    def transcribe(self, audio_path):
        raise RuntimeError(f"cannot decode {audio_path}")


def test_call_writes_each_segment_in_time_order(speech_audio, tmp_path):
    later = TranscriptSegment(start=4.0, end=5.5, text="later café")
    same_start_long = TranscriptSegment(start=1.0, end=3.0, text="ends later")
    earlier = TranscriptSegment(start=1.0, end=2.0, text="earlier words")
    segments = [later, same_start_long, earlier]
    output_path = tmp_path / "transcript.json"
    received_events = []
    event_bus = EventBus()

    def remember(details):
        assert output_path.is_file()
        received_events.append(details)

    event_bus.subscribe(EVENT_SPEECH_TRANSCRIBED, remember)
    transcriber = PreparedTranscriber(segments)
    command = TranscribeSpeech(
        audio_path=speech_audio,
        output_path=output_path,
        event_bus=event_bus,
        transcriber=transcriber,
    )

    command.call()

    transcript_text = output_path.read_text()
    records = json.loads(transcript_text)
    assert "café" in transcript_text
    assert len(records) == len(segments)
    times = []
    for record in records:
        assert set(record) == {"start", "end", "text"}
        times.append((record["start"], record["end"]))
    assert times == sorted(times)
    for segment in segments:
        matches = []
        for record in records:
            same_start = record["start"] == segment.start
            same_end = record["end"] == segment.end
            if same_start and same_end:
                matches.append(record)
        assert len(matches) == 1
        match = matches[0]
        assert match["text"] == segment.text
    assert len(received_events) == 1
    event_details = received_events[0]
    assert event_details["output_path"] == str(output_path)
    assert transcriber.audio_paths == [str(speech_audio)]


def test_call_writes_an_empty_list_when_there_is_no_speech(speech_audio, tmp_path):
    output_path = tmp_path / "transcript.json"
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_SPEECH_TRANSCRIBED, received_events.append)
    command = TranscribeSpeech(
        audio_path=speech_audio,
        output_path=output_path,
        event_bus=event_bus,
        transcriber=PreparedTranscriber([]),
    )

    command.call()

    transcript_text = output_path.read_text()
    records = json.loads(transcript_text)
    assert records == []
    assert len(received_events) == 1


def test_call_rejects_a_missing_audio_file(tmp_path):
    audio_path = tmp_path / "missing.wav"
    output_path = tmp_path / "transcript.json"
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_SPEECH_TRANSCRIBED, received_events.append)
    command = TranscribeSpeech(
        audio_path=audio_path,
        output_path=output_path,
        event_bus=event_bus,
        transcriber=BrokenTranscriber(),
    )

    with pytest.raises(AudioUnreadable, match="does not exist"):
        command.call()

    assert not output_path.exists()
    assert received_events == []


def test_call_rejects_an_unreadable_audio_file(speech_audio, tmp_path):
    speech_audio.chmod(0)
    output_path = tmp_path / "transcript.json"
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_SPEECH_TRANSCRIBED, received_events.append)
    transcriber = PreparedTranscriber([])
    command = TranscribeSpeech(
        audio_path=speech_audio,
        output_path=output_path,
        event_bus=event_bus,
        transcriber=transcriber,
    )

    with pytest.raises(AudioUnreadable, match="Could not read"):
        command.call()

    assert transcriber.audio_paths == []
    assert not output_path.exists()
    assert received_events == []


def test_call_rejects_audio_the_transcriber_cannot_read(speech_audio, tmp_path):
    output_path = tmp_path / "transcript.json"
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_SPEECH_TRANSCRIBED, received_events.append)
    command = TranscribeSpeech(
        audio_path=speech_audio,
        output_path=output_path,
        event_bus=event_bus,
        transcriber=BrokenTranscriber(),
    )

    with pytest.raises(AudioUnreadable, match="Could not read"):
        command.call()

    assert not output_path.exists()
    assert received_events == []
