from video_voice_replacer.errors import SpeechFailed


def require_api_key(api_key):
    message = "Set XAI_API_KEY to your xAI API key."
    if api_key is None:
        raise SpeechFailed(message)
    stripped = api_key.strip()
    if stripped == "":
        raise SpeechFailed(message)
    return stripped
