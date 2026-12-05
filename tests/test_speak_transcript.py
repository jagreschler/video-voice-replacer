import array
import wave

from tests.media_probe import measure_duration
from video_voice_replacer.mock_speech_client import MockSpeechClient
from video_voice_replacer.cli import main
from video_voice_replacer.events import EVENT_SPEECH_SYNTHESIZED, EventBus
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

    def decline(*, character_count, estimated_dollars):
        seen["character_count"] = character_count
        seen["estimated_dollars"] = estimated_dollars
        return False

    command = SpeakTranscript(
        transcript_path=transcript_path,
        output_path=output_path,
        event_bus=event_bus,
        speech_client=speech_client,
        confirmer=decline,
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
    )

    command.call()

    duration = measure_duration(output_path)
    samples, sample_rate = _read_samples(output_path)
    first_line = _slice_seconds(samples, sample_rate, 0.05, 0.25)
    gap = _slice_seconds(samples, sample_rate, 0.6, 0.9)
    second_line = _slice_seconds(samples, sample_rate, 1.05, 1.25)
    assert speech_client.texts == ["one", "two"]
    assert duration >= 2.5
    assert _peak(first_line) > 3000
    assert _peak(gap) == 0
    assert _peak(second_line) > 3000
    assert _rising_crossings(first_line) > 20
    assert _rising_crossings(second_line) > 20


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
    )

    captured = capsys.readouterr()
    duration = measure_duration(output_path)
    samples, sample_rate = _read_samples(output_path)
    early = _slice_seconds(samples, sample_rate, 5.2, 5.6)
    still_first = _slice_seconds(samples, sample_rate, 6.1, 6.5)
    second = _slice_seconds(samples, sample_rate, 6.9, 7.3)
    before = _slice_seconds(samples, sample_rate, 4.0, 5.0)
    early_crossings = _rising_crossings(early)
    still_crossings = _rising_crossings(still_first)
    second_crossings = _rising_crossings(second)
    pitch_ratio = max(early_crossings, second_crossings) / min(early_crossings, second_crossings)
    assert exit_code == 0
    assert _peak(before) == 0
    assert _peak(early) > 3000
    assert _peak(still_first) > 3000
    assert _peak(second) > 3000
    assert abs(early_crossings - still_crossings) < early_crossings * 0.25
    assert pitch_ratio > 1.2
    assert duration >= 1.6 + 1.6
    assert "Line at 0:05.1 ran long; later lines shifted by 0.8s." in captured.out


def _accept(*, character_count, estimated_dollars):
    return True


def _read_samples(path):
    wav_file = wave.open(str(path), "rb")
    try:
        frames = wav_file.readframes(wav_file.getnframes())
        sample_rate = wav_file.getframerate()
    finally:
        wav_file.close()
    samples = array.array("h")
    samples.frombytes(frames)
    return samples, sample_rate


def _slice_seconds(samples, sample_rate, start, end):
    start_index = round(start * sample_rate)
    end_index = round(end * sample_rate)
    window = samples[start_index:end_index]
    return window


def _peak(samples):
    loudest = 0
    for sample in samples:
        level = abs(sample)
        if level > loudest:
            loudest = level
    return loudest


def _rising_crossings(samples):
    count = 0
    previous = 0
    for sample in samples:
        if previous <= 0 and sample > 0:
            count = count + 1
        previous = sample
    return count
