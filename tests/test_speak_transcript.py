import pytest

from tests.audio_probe import peak, read_samples, rising_crossings, slice_seconds
from tests.media_probe import measure_duration
from video_voice_replacer.mock_speech_client import MockSpeechClient
from video_voice_replacer.cli import main
from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.events import EVENT_SPEECH_SYNTHESIZED, EventBus
from video_voice_replacer.fixed_voice_catalog import FixedVoiceCatalog
from video_voice_replacer.listed_voice import ListedVoice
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

    def decline(*, voice_id, character_count, estimated_dollars):
        seen["voice_id"] = voice_id
        seen["character_count"] = character_count
        seen["estimated_dollars"] = estimated_dollars
        return False

    command = SpeakTranscript(
        transcript_path=transcript_path,
        output_path=output_path,
        event_bus=event_bus,
        speech_client=speech_client,
        confirmer=decline,
        voice_id="eve",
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
        voice_id="eve",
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
        voice_id="eve",
    )

    command.call()

    assert len(received_events) == 1
    event_details = received_events[0]
    assert event_details["output_path"] == str(output_path)


def test_a_long_clip_keeps_every_frame_and_warns(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path = tmp_path / "transcript.json"
    output_path = tmp_path / "voice.wav"
    segments = [
        TranscriptSegment(start=5.1, end=5.5, text="first"),
        TranscriptSegment(start=5.9, end=6.4, text="second"),
    ]
    write_transcript(transcript_path, segments)

    class LongClipFactory:
        def call(self):
            return MockSpeechClient(duration_seconds=1.6)

    exit_code = main(
        ["speak", str(transcript_path), str(output_path), "--yes"],
        build_speech_client=LongClipFactory(),
        voice_catalog=_eve_catalog(),
    )

    captured = capsys.readouterr()
    duration = measure_duration(output_path)
    samples, sample_rate = read_samples(output_path)
    early = slice_seconds(samples, sample_rate, 5.2, 5.6)
    still_first = slice_seconds(samples, sample_rate, 6.1, 6.5)
    second = slice_seconds(samples, sample_rate, 6.9, 7.3)
    before = slice_seconds(samples, sample_rate, 4.0, 5.0)
    early_crossings = rising_crossings(early)
    still_crossings = rising_crossings(still_first)
    second_crossings = rising_crossings(second)
    pitch_ratio = max(early_crossings, second_crossings) / min(early_crossings, second_crossings)
    assert exit_code == 0
    assert peak(before) == 0
    assert peak(early) > 3000
    assert peak(still_first) > 3000
    assert peak(second) > 3000
    assert abs(early_crossings - still_crossings) < early_crossings * 0.25
    assert pitch_ratio > 1.2
    assert duration >= 1.6 + 1.6
    assert "Line at 0:05.1 ran long; later lines shifted by 0.8s." in captured.out


def test_blank_lines_stay_silent_and_are_left_out_of_the_cost(tmp_path):
    transcript_path = tmp_path / "transcript.json"
    output_path = tmp_path / "voice.wav"
    segments = [
        TranscriptSegment(start=0.0, end=1.0, text=""),
        TranscriptSegment(start=1.0, end=1.5, text="   "),
        TranscriptSegment(start=1.5, end=2.2, text=" hello"),
        TranscriptSegment(start=2.2, end=3.5, text="\n"),
    ]
    write_transcript(transcript_path, segments)
    speech_client = MockSpeechClient()
    seen = {}

    def accept(*, voice_id, character_count, estimated_dollars):
        seen["character_count"] = character_count
        return True

    command = SpeakTranscript(
        transcript_path=transcript_path,
        output_path=output_path,
        event_bus=EventBus(),
        speech_client=speech_client,
        confirmer=accept,
        voice_id="eve",
    )

    command.call()

    duration = measure_duration(output_path)
    samples, sample_rate = read_samples(output_path)
    leading_gap = slice_seconds(samples, sample_rate, 0.2, 0.8)
    spoken = slice_seconds(samples, sample_rate, 1.6, 1.9)
    trailing_gap = slice_seconds(samples, sample_rate, 2.6, 3.2)
    assert speech_client.texts == [" hello"]
    assert seen["character_count"] == len(" hello")
    assert duration >= 3.5
    assert peak(leading_gap) == 0
    assert peak(spoken) > 3000
    assert peak(trailing_gap) == 0


def test_an_all_blank_transcript_is_not_priced_or_spoken(tmp_path):
    transcript_path = tmp_path / "transcript.json"
    output_path = tmp_path / "voice.wav"
    segments = [
        TranscriptSegment(start=0.0, end=1.0, text=""),
        TranscriptSegment(start=1.0, end=2.0, text=" \t"),
    ]
    write_transcript(transcript_path, segments)
    speech_client = MockSpeechClient()
    asked = []

    def confirmer(*, voice_id, character_count, estimated_dollars):
        asked.append(character_count)
        return True

    command = SpeakTranscript(
        transcript_path=transcript_path,
        output_path=output_path,
        event_bus=EventBus(),
        speech_client=speech_client,
        confirmer=confirmer,
        voice_id="eve",
    )

    with pytest.raises(SpeechFailed, match="nothing to speak"):
        command.call()

    assert asked == []
    assert speech_client.texts == []
    assert not output_path.exists()


def test_a_tiny_overrun_prints_nothing_and_a_long_one_prints(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    transcript_path = tmp_path / "transcript.json"
    output_path = tmp_path / "voice.wav"
    segments = [
        TranscriptSegment(start=0.0, end=0.3, text="one"),
        TranscriptSegment(start=0.36, end=0.5, text="two"),
        TranscriptSegment(start=0.8, end=1.2, text="three"),
    ]
    write_transcript(transcript_path, segments)

    class TwoLengthFactory:
        def call(self):
            return _TwoLengthClient()

    exit_code = main(
        ["speak", str(transcript_path), str(output_path), "--yes"],
        build_speech_client=TwoLengthFactory(),
        voice_catalog=_eve_catalog(),
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Line at 0:00.0 ran long" not in captured.out
    assert "0.0s" not in captured.out
    assert "Line at 0:00.4 ran long; later lines shifted by 1.2s." in captured.out


class _TwoLengthClient:
    def __init__(self):
        self.texts = []

    def synthesize(self, text):
        self.texts.append(text)
        count = len(self.texts)
        duration = 0.2
        if count == 1:
            duration = 0.4
        if count == 2:
            duration = 1.6
        client = MockSpeechClient(duration_seconds=duration)
        wav_bytes = client.synthesize(text)
        return wav_bytes


def _eve_catalog():
    voice = ListedVoice(voice_id="eve", name="Eve")
    catalog = FixedVoiceCatalog(voices=[voice])
    return catalog


def _accept(*, voice_id, character_count, estimated_dollars):
    return True
