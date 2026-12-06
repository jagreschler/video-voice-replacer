from tests.audio_probe import peak, read_samples, rising_crossings, slice_seconds
from tests.media_probe import measure_duration
from video_voice_replacer.events import EVENT_SPEECH_SYNTHESIZED, EventBus
from video_voice_replacer.mock_speech_client import MockSpeechClient
from video_voice_replacer.speak_transcript import SpeakTranscript
from video_voice_replacer.speech_cost import estimate_speech_cost
from video_voice_replacer.transcript_file import write_transcript
from video_voice_replacer.transcript_segment import TranscriptSegment


def test_declining_makes_no_call_and_writes_no_file(tmp_path):
    transcript_path = tmp_path / "transcript.json"
    output_path = tmp_path / "voice.wav"
    segment = TranscriptSegment(start=0.0, end=1.0, text="hello")
    write_transcript(transcript_path, [segment])
    speech_client = MockSpeechClient()
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_SPEECH_SYNTHESIZED, received_events.append)
    seen = {}

    def decline(*, voice_label, character_count, estimated_dollars):
        seen["voice_label"] = voice_label
        seen["character_count"] = character_count
        seen["estimated_dollars"] = estimated_dollars
        return False

    command = SpeakTranscript(
        transcript_path=transcript_path,
        output_path=output_path,
        event_bus=event_bus,
        speech_client=speech_client,
        confirmer=decline,
        voice_label="eve",
    )

    timeline = command.call()

    assert timeline is None
    assert seen["character_count"] == len(segment.text)
    assert speech_client.texts == []
    assert not output_path.exists()
    assert received_events == []


def test_estimate_is_fifteen_dollars_per_million_characters():
    segments = [
        TranscriptSegment(start=0.0, end=1.0, text="a" * 200_000),
        TranscriptSegment(start=1.0, end=2.0, text="b" * 300_000),
    ]

    cost = estimate_speech_cost(segments)

    assert cost.character_count == 500_000
    assert cost.estimated_dollars == 500_000 * 15 / 1_000_000


def test_segments_land_at_their_start_times(tmp_path):
    transcript_path = tmp_path / "transcript.json"
    output_path = tmp_path / "voice.wav"
    segments = [
        TranscriptSegment(start=0.0, end=0.4, text="one"),
        TranscriptSegment(start=1.0, end=2.5, text="two"),
    ]
    write_transcript(transcript_path, segments)
    speech_client = MockSpeechClient()
    event_bus = EventBus()
    command = SpeakTranscript(
        transcript_path=transcript_path,
        output_path=output_path,
        event_bus=event_bus,
        speech_client=speech_client,
        confirmer=_accept,
        voice_label="eve",
    )

    command.call()

    duration = measure_duration(output_path)
    samples, sample_rate = read_samples(output_path)
    first_line = slice_seconds(samples, sample_rate, 0.05, 0.25)
    gap = slice_seconds(samples, sample_rate, 0.6, 0.9)
    second_line = slice_seconds(samples, sample_rate, 1.05, 1.25)
    assert speech_client.texts == ["one", "two"]
    assert duration >= 2.5
    assert peak(first_line) > 3000
    assert peak(gap) == 0
    assert peak(second_line) > 3000
    assert rising_crossings(first_line) > 20
    assert rising_crossings(second_line) > 20


def test_speech_synthesized_fires_after_the_file_exists(tmp_path):
    transcript_path = tmp_path / "transcript.json"
    output_path = tmp_path / "voice.wav"
    segment = TranscriptSegment(start=0.2, end=1.0, text="hello there")
    write_transcript(transcript_path, [segment])
    received_events = []
    event_bus = EventBus()

    def remember(details):
        assert output_path.is_file()
        received_events.append(details)

    event_bus.subscribe(EVENT_SPEECH_SYNTHESIZED, remember)
    command = SpeakTranscript(
        transcript_path=transcript_path,
        output_path=output_path,
        event_bus=event_bus,
        speech_client=MockSpeechClient(),
        confirmer=_accept,
        voice_label="eve",
    )

    command.call()

    assert len(received_events) == 1
    event_details = received_events[0]
    assert event_details["output_path"] == str(output_path)


def _accept(*, voice_label, character_count, estimated_dollars):
    return True
