# video-voice-replacer

Replaces the speech in a video with a new AI voice.

This version does three steps: it copies the audio track out of a video and saves it as a WAV file, writes a timed transcript of the speech in that WAV, then opens a window so you can fix the words. Later versions will record a new voice.

## Install

You need Python 3.12 or newer, and [FFmpeg](https://ffmpeg.org/) (the `ffmpeg` and `ffprobe` commands).

```bash
# macOS
brew install ffmpeg

# Ubuntu / Debian
sudo apt install ffmpeg python3-tk
```

On Windows, install FFmpeg from the website and add it to your PATH.

Then, in this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

`pip install -e ".[dev]"` installs this project in editable mode (Python uses the files in this folder) and installs pytest for the tests.

## Extract audio

```bash
video-voice-replacer extract-audio input.mp4 output.wav
```

`output.wav` is the audio track from `input.mp4`. If `ffmpeg` is missing, or the video has no audio track, the command prints an error and exits with status 1.

## Transcribe speech

```bash
video-voice-replacer transcribe input.wav transcript.json
```

`transcript.json` is a list of segments. Each segment has `start` and `end` in seconds, and `text` for the words spoken in that stretch. If the audio file is missing or cannot be read, the command prints a short error and exits with status 1. If transcription fails for another reason, the message names that reason and the command still exits with status 1.

The first run downloads the small Whisper `base` model (free, on this computer, no API key). Later runs reuse it. See `docs/features.md` for where the code and tests live.

## Edit transcript

```bash
video-voice-replacer edit transcript.json
```

A window opens with one row per segment. The time range is shown and cannot be edited. The words sit in a text field. Save writes those words back to the same file. The times stay the same. If the file is missing or is not a transcript, the command prints a short error and exits with status 1, and no window opens.

The window uses Tkinter, which comes with Python. On Ubuntu or Debian, if Python says `tkinter` is missing, install it with `sudo apt install python3-tk`.

## Tests

```bash
pytest
```

The tests build tiny videos and WAV files with FFmpeg on the fly, so you do not need to commit any media files. They pass a fake transcriber, so they do not download the Whisper model.
