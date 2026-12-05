# video-voice-replacer

Replaces the speech in a video with a new AI voice.

This version does the first step only: it copies the audio track out of a video and saves it as a WAV file. Later versions will transcribe that audio, let you edit the words, and record a new voice.

## Install

You need Python 3.12 or newer, and [FFmpeg](https://ffmpeg.org/) (the `ffmpeg` and `ffprobe` commands).

```bash
# macOS
brew install ffmpeg

# Ubuntu / Debian
sudo apt install ffmpeg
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

## Tests

```bash
pytest
```

The tests build tiny videos with FFmpeg on the fly, so you do not need to commit any media files.
