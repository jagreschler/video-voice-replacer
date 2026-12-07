from video_voice_replacer.fixed_voice_catalog import FixedVoiceCatalog
from video_voice_replacer.listed_voice import ListedVoice


def eve_catalog():
    voice = ListedVoice(voice_id="eve", name="Eve")
    catalog = FixedVoiceCatalog(voices=[voice])
    return catalog


def voice_catalog(*voice_ids):
    voices = []
    for voice_id in voice_ids:
        voice = ListedVoice(voice_id=voice_id, name=voice_id)
        voices.append(voice)
    catalog = FixedVoiceCatalog(voices=voices)
    return catalog


def named_catalog(builtin, custom):
    voices = []
    for voice_id, name in builtin:
        voice = ListedVoice(voice_id=voice_id, name=name)
        voices.append(voice)
    custom_voices = []
    for voice_id, name in custom:
        voice = ListedVoice(voice_id=voice_id, name=name)
        custom_voices.append(voice)
    catalog = FixedVoiceCatalog(voices=voices, custom_voices=custom_voices)
    return catalog
