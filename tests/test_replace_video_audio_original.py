import subprocess

from video_voice_replacer.events import EVENT_VIDEO_AUDIO_REPLACED, EventBus
from video_voice_replacer.replace_video_audio import ReplaceVideoAudio


def test_call_publishes_the_original_path(tmp_path, monkeypatch):
    video_path = tmp_path / "input.mp4"
    voice_path = tmp_path / "new-voice.wav"
    original_path = tmp_path / "voice.wav"
    output_path = tmp_path / "output.mp4"
    video_path.write_bytes(b"video")
    voice_path.write_bytes(b"voice")
    original_path.write_bytes(b"original")
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VIDEO_AUDIO_REPLACED, received_events.append)

    def succeed(command):
        output_path.write_bytes(b"ok")
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(
        "video_voice_replacer.replace_video_audio.run_command",
        succeed,
    )
    command = ReplaceVideoAudio(
        video_path=video_path,
        audio_path=voice_path,
        output_path=output_path,
        original_path=original_path,
        event_bus=event_bus,
    )
    command.call()

    assert len(received_events) == 1
    assert received_events[0]["original_path"] == str(original_path)
    assert "background_path" not in received_events[0]


def test_call_omits_the_original_path_without_the_flag(tmp_path, monkeypatch):
    video_path = tmp_path / "input.mp4"
    voice_path = tmp_path / "new-voice.wav"
    output_path = tmp_path / "output.mp4"
    video_path.write_bytes(b"video")
    voice_path.write_bytes(b"voice")
    received_events = []
    event_bus = EventBus()
    event_bus.subscribe(EVENT_VIDEO_AUDIO_REPLACED, received_events.append)

    def succeed(command):
        output_path.write_bytes(b"ok")
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(
        "video_voice_replacer.replace_video_audio.run_command",
        succeed,
    )
    command = ReplaceVideoAudio(
        video_path=video_path,
        audio_path=voice_path,
        output_path=output_path,
        event_bus=event_bus,
    )
    command.call()

    assert "original_path" not in received_events[0]
