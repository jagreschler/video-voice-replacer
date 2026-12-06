import tempfile
from pathlib import Path

from video_voice_replacer.apply_voice_gain import ApplyVoiceGain
from video_voice_replacer.events import (
    EVENT_LOUDNESS_MATCHED,
    EVENT_LOUDNESS_MATCH_SKIPPED,
)
from video_voice_replacer.measure_integrated_loudness import (
    MeasureIntegratedLoudness,
)

MAX_VOICE_GAIN_DB = 12.0


class MatchVoiceLoudness:
    def __init__(
        self,
        *,
        video_path,
        voice_path,
        event_bus,
        original_path=None,
        loudness_reference_path=None,
    ):
        self.video_path = str(video_path)
        self.voice_path = str(voice_path)
        self.event_bus = event_bus
        self.original_path = None
        if original_path is not None:
            self.original_path = str(original_path)
        self.loudness_reference_path = None
        if loudness_reference_path is not None:
            self.loudness_reference_path = str(loudness_reference_path)
        self.matched_path = self.voice_path
        self.gained_path = None
        self.gain_db = None
        self.skipped = False

    def call(self):
        gain_db = self._gain_db()
        if gain_db is None:
            self.skipped = True
            return self.matched_path
        self.gain_db = gain_db
        if gain_db == 0:
            return self.matched_path
        self.matched_path = self._write_gained_voice(gain_db)
        return self.matched_path

    def cleanup(self):
        if self.gained_path is None:
            return
        Path(self.gained_path).unlink(missing_ok=True)
        self.gained_path = None

    def publish(self):
        if self.skipped:
            self.event_bus.publish(EVENT_LOUDNESS_MATCH_SKIPPED)
            return
        self.event_bus.publish(EVENT_LOUDNESS_MATCHED, gain_db=self.gain_db)

    def _gain_db(self):
        reference = self._measure(self._reference_path())
        voice = self._measure(self.voice_path)
        if reference is None or voice is None:
            return None
        return _clamp_gain(reference - voice)

    def _reference_path(self):
        if self.loudness_reference_path is not None:
            return self.loudness_reference_path
        if self.original_path is not None:
            return self.original_path
        return self.video_path

    def _measure(self, audio_path):
        command = MeasureIntegratedLoudness(audio_path=audio_path)
        return command.call()

    def _write_gained_voice(self, gain_db):
        gained_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        gained_file.close()
        self.gained_path = gained_file.name
        command = ApplyVoiceGain(
            audio_path=self.voice_path,
            output_path=self.gained_path,
            gain_db=gain_db,
        )
        command.call()
        return self.gained_path


def _clamp_gain(gain_db):
    if gain_db > MAX_VOICE_GAIN_DB:
        gain_db = MAX_VOICE_GAIN_DB
    if gain_db < -MAX_VOICE_GAIN_DB:
        gain_db = -MAX_VOICE_GAIN_DB
    gain_db = round(gain_db, 1)
    if gain_db == 0:
        return 0.0
    return gain_db
