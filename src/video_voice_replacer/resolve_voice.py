from video_voice_replacer.errors import SpeechFailed


class ResolveVoice:
    def __init__(self, *, catalog, voice_id):
        self.catalog = catalog
        self.voice_id = voice_id

    def call(self):
        typed = self.voice_id.strip()
        voices = _voices_or_none(self.catalog.list_voices)
        if voices is None:
            return typed
        if _id_is_listed(voices, typed):
            return typed
        custom_voices = _voices_or_none(self.catalog.list_custom_voices)
        if custom_voices is None:
            return typed
        if _id_is_listed(custom_voices, typed):
            return typed
        named = _voices_named(custom_voices, typed)
        if len(named) == 1:
            voice = named[0]
            return voice.voice_id
        if len(named) > 1:
            message = _duplicate_name_message(typed, named)
            raise SpeechFailed(message)
        message = (
            f"Unknown voice: {typed}. "
            "Run video-voice-replacer voices to see the choices."
        )
        raise SpeechFailed(message)


def voice_label(*, typed, resolved_id):
    if typed.casefold() == resolved_id.casefold():
        return typed
    label = f"{typed} ({resolved_id})"
    return label


def _voices_or_none(load_voices):
    try:
        voices = load_voices()
    except SpeechFailed:
        return None
    return voices


def _id_is_listed(voices, typed):
    wanted = typed.casefold()
    for voice in voices:
        folded = voice.voice_id.casefold()
        if folded == wanted:
            return True
    return False


def _voices_named(voices, typed):
    wanted = typed.strip().casefold()
    matches = []
    for voice in voices:
        name = voice.name.strip().casefold()
        if name == wanted:
            matches.append(voice)
    return matches


def _duplicate_name_message(typed, voices):
    ids = []
    for voice in voices:
        ids.append(voice.voice_id)
    joined = ", ".join(ids)
    message = (
        f"More than one custom voice is named {typed}: {joined}. "
        "Use the id instead."
    )
    return message
