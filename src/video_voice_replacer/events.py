EVENT_AUDIO_EXTRACTED = "audio_extracted"
EVENT_SPEECH_TRANSCRIBED = "speech_transcribed"
EVENT_TRANSCRIPT_SAVED = "transcript_saved"
EVENT_SPEECH_SYNTHESIZED = "speech_synthesized"
EVENT_LINES_FITTED = "lines_fitted"
EVENT_VIDEO_AUDIO_REPLACED = "video_audio_replaced"
EVENT_LOUDNESS_MATCHED = "loudness_matched"
EVENT_LOUDNESS_MATCH_SKIPPED = "loudness_match_skipped"
EVENT_VOICE_SEPARATED = "voice_separated"
EVENT_VOICES_LISTED = "voices_listed"
EVENT_VOICE_SAMPLED = "voice_sampled"
EVENT_VOICE_SAMPLE_SKIPPED = "voice_sample_skipped"
EVENT_VOICE_SAMPLE_FAILED = "voice_sample_failed"


class EventBus:
    def __init__(self):
        self.listeners = {}

    def subscribe(self, event_name, listener):
        event_listeners = self.listeners.get(event_name)
        if event_listeners is None:
            event_listeners = []
            self.listeners[event_name] = event_listeners
        event_listeners.append(listener)

    def publish(self, event_name, **details):
        event_listeners = self.listeners.get(event_name, [])
        for listener in event_listeners:
            listener(details)
