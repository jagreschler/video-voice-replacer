# Features

- Extract audio — copy a video's audio track to a WAV file. Code: `src/video_voice_replacer/extract_audio.py`. Tests: `tests/test_extract_audio.py`, `tests/test_cli.py`.
- Transcribe speech — write a timed JSON transcript of a WAV file. Code: `src/video_voice_replacer/transcribe_speech.py`. Whisper adapter: `src/video_voice_replacer/whisper_transcriber.py`. Tests: `tests/test_transcribe_speech.py`, `tests/test_whisper_transcriber.py`, `tests/test_cli.py`.
