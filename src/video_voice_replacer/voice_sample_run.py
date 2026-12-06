class VoiceSampleRun:
    def __init__(self, *, output_directory, written_voice_ids, failed_voice_ids):
        self.output_directory = output_directory
        self.written_voice_ids = written_voice_ids
        self.failed_voice_ids = failed_voice_ids
