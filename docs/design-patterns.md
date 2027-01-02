# Design patterns

These are the patterns this code actually uses. Each entry says what the pattern is for here, and names real files.

## Command

A pipeline step is a class. The caller passes the paths and the event bus in, and `call()` does the work. The CLI parses arguments and calls that method. Tests call the same method.

- `src/video_voice_replacer/extract_audio.py`
- `src/video_voice_replacer/speak_transcript.py`
- `src/video_voice_replacer/replace_video_audio.py`

## Query

Some `call()` methods answer a question and do not write an output file. The caller uses the value that comes back.

- `src/video_voice_replacer/resolve_voice.py` returns the voice id to send.
- `src/video_voice_replacer/measure_integrated_loudness.py` returns a loudness number, or nothing when the measurement cannot be trusted.
- `src/video_voice_replacer/separation_device.py` returns which device separation should use.

## Probe

A probe reads a media file and returns a short description of it. `AudioFormatProbe` asks ffprobe for the sample rate and channel layout of a background file, and returns an `AudioFormat`. It does not build or run the mix.

- `src/video_voice_replacer/audio_format_probe.py`
- `src/video_voice_replacer/audio_format.py`

## Value object

A small object carries a few fields from one step to the next. It does not do the pipeline work. When the words in a transcript change, the editor builds a new segment and keeps the original start and end.

- `src/video_voice_replacer/transcript_segment.py`
- `src/video_voice_replacer/audio_format.py`
- `src/video_voice_replacer/listed_voice.py`

## Protocol

Callers depend on a method name, not on a base class. A speech client needs `synthesize`. A transcriber needs `transcribe`. A separator needs `separate`. The real adapter and a test fake can both be passed in, as long as they have that method.

- `src/video_voice_replacer/speak_transcript.py`
- `src/video_voice_replacer/transcribe_speech.py`
- `src/video_voice_replacer/separate_voice.py`

## Factory

A factory builds the object a later step will use. `BuildSpeechClient` returns the dry-run speech client or the real one. `VoiceSpeechClients` builds one client for a given voice id the same way.

- `src/video_voice_replacer/build_speech_client.py`
- `src/video_voice_replacer/voice_speech_clients.py`

## Null Object

When loudness matching is turned off, `ReplaceVideoAudio` uses `UnchangedVoiceLoudness` in place of `MatchVoiceLoudness`. The stand-in has the same methods. `call()` returns the original voice path. `cleanup()` and `publish()` do nothing. The caller always writes the matched path, then cleans up and publishes.

- `src/video_voice_replacer/unchanged_voice_loudness.py`
- `src/video_voice_replacer/match_voice_loudness.py`
- `src/video_voice_replacer/replace_video_audio.py`

## Event listener

`EventBus` keeps a list of listeners for each event name. A command publishes after the work is done. The CLI subscribes print functions, so the command class does not print.

- `src/video_voice_replacer/events.py`
- `src/video_voice_replacer/replace_audio_command.py`
- `src/video_voice_replacer/speak_command.py`

## Adapter

An adapter is the only place that talks to one outside tool. The command calls a small method and does not import that tool.

- `src/video_voice_replacer/xai_speech_client.py` sends text to the speech API.
- `src/video_voice_replacer/whisper_transcriber.py` runs local speech-to-text.
- `src/video_voice_replacer/voice_separator.py` runs local voice separation.

## Builder

A builder returns the argument list for an external program and does not run it. The command that asked for the list is the one that runs it.

- `src/video_voice_replacer/build_replace_audio_command.py`
- `src/video_voice_replacer/build_original_voice_mix.py`

## Entry point

Installing the package creates the `video-voice-replacer` command. That command calls `console_main`, which runs `main` and exits with the status `main` returns.

- `pyproject.toml`
- `src/video_voice_replacer/cli.py`
