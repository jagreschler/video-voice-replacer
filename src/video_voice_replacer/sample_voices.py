from pathlib import Path

from video_voice_replacer.errors import SpeechFailed
from video_voice_replacer.events import EVENT_VOICE_SAMPLED
from video_voice_replacer.speech_cost import estimate_character_cost
from video_voice_replacer.voice_sample_run import VoiceSampleRun

DEFAULT_SAMPLE_TEXT = "Hi, this is how I sound reading your video."


class SampleVoices:
    def __init__(
        self,
        *,
        catalog,
        event_bus,
        speech_client_factory,
        confirmer,
        sample_text,
        output_directory,
        force,
        report_saved_voice,
        report_failed_voice,
    ):
        self.catalog = catalog
        self.event_bus = event_bus
        self.speech_client_factory = speech_client_factory
        self.confirmer = confirmer
        self.sample_text = sample_text
        self.output_directory = output_directory
        self.force = force
        self.report_saved_voice = report_saved_voice
        self.report_failed_voice = report_failed_voice

    def call(self):
        voices = self.catalog.list_voices()
        output_directory = Path(self.output_directory)
        pending_voices = []
        for voice in voices:
            sample_path = output_directory / f"{voice.voice_id}.wav"
            if sample_path.exists() and not self.force:
                self.report_saved_voice(voice_id=voice.voice_id)
            else:
                pending_voices.append(voice)
        if len(pending_voices) == 0:
            result = VoiceSampleRun(
                output_directory=str(output_directory),
                written_voice_ids=[],
                failed_voice_ids=[],
            )
            return result
        voice_count = len(pending_voices)
        character_count = len(self.sample_text) * voice_count
        cost = estimate_character_cost(character_count)
        confirmed = self.confirmer(
            voice_count=voice_count,
            character_count=cost.character_count,
            estimated_dollars=cost.estimated_dollars,
        )
        if not confirmed:
            return None
        output_directory.mkdir(parents=True, exist_ok=True)
        written_voice_ids = []
        failed_voice_ids = []
        for voice in pending_voices:
            sample_path = output_directory / f"{voice.voice_id}.wav"
            try:
                speech_client = self.speech_client_factory.call(voice.voice_id)
                wav_bytes = speech_client.synthesize(self.sample_text)
            except SpeechFailed as error:
                failed_voice_ids.append(voice.voice_id)
                self.report_failed_voice(
                    voice_id=voice.voice_id,
                    message=str(error),
                )
                continue
            sample_path.write_bytes(wav_bytes)
            written_voice_ids.append(voice.voice_id)
            self.event_bus.publish(
                EVENT_VOICE_SAMPLED,
                voice_id=voice.voice_id,
                output_path=str(sample_path),
            )
        result = VoiceSampleRun(
            output_directory=str(output_directory),
            written_voice_ids=written_voice_ids,
            failed_voice_ids=failed_voice_ids,
        )
        return result
