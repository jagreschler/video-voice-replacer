# Features

- Extract audio — copy a video's audio track to a WAV file. Code: `src/video_voice_replacer/extract_audio.py`. Tests: `tests/test_extract_audio.py`, `tests/test_cli.py`.
- Transcribe speech — write a timed JSON transcript of a WAV file. Code: `src/video_voice_replacer/transcribe_speech.py`. Whisper adapter: `src/video_voice_replacer/whisper_transcriber.py`. Tests: `tests/test_transcribe_speech.py`, `tests/test_whisper_transcriber.py`, `tests/test_cli.py`.
- Edit transcript — fix the words in a transcript before it is re-voiced. Code: `src/video_voice_replacer/save_transcript.py`, `src/video_voice_replacer/transcript_editor.py`. Tests: `tests/test_save_transcript.py`, `tests/test_transcript_file.py`, `tests/test_transcript_editor.py`, `tests/test_cli.py`.
- Speak transcript — turn an edited transcript into a new voice WAV, after a cost check. Code: `src/video_voice_replacer/speak_transcript.py`, `src/video_voice_replacer/speech_cost.py`. xAI adapter: `src/video_voice_replacer/xai_speech_client.py`. Tests: `tests/test_speak_transcript.py`, `tests/test_xai_speech_client.py`, `tests/test_cli.py`.
