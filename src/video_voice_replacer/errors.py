class MissingFfmpeg(Exception):
    pass


class NoAudioTrack(Exception):
    pass


class VideoUnreadable(Exception):
    pass


class AudioUnreadable(Exception):
    pass


class TranscriptionFailed(Exception):
    pass


class TranscriptUnreadable(Exception):
    pass


class SpeechFailed(Exception):
    pass


class OutputMatchesInput(Exception):
    pass


class AudioReplaceFailed(Exception):
    pass


class VoiceSeparationFailed(Exception):
    pass
