# video-voice-replacer

Replaces the speech in a video with a new AI voice.

This version copies the audio track out of a video and saves it as a WAV file, splits that WAV into the voice and the background, writes a timed transcript of the speech, opens a window so you can fix the words, speaks those words in a new voice, then puts that voice back into a copy of the video. The split is what a later step will use to keep the original background under the new voice. `replace-audio` still replaces the whole sound track.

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

## Separate the voice

```bash
video-voice-replacer separate-voice input.wav --voice voice.wav --background background.wav
```

`voice.wav` is the speech from `input.wav`. `background.wav` is everything else: music, noise, and any sound that is not the voice. Both files are 32-bit float WAVs, so a loud background keeps its level instead of being turned down. FFmpeg can read them. Both files are written, or neither is. If the audio file is missing or cannot be read, or the two output paths are the same file, or an output path is the input file, the command prints a short error and exits with status 1. Nothing is left half-written.

On a Mac with Apple's GPU, separation runs there. If that fails, it runs once on the CPU. Other computers use the CPU.

The first run downloads the Demucs `htdemucs` model (free, on this computer, no API key, about 80 MB). Later runs reuse it. The tests use a fake separator, so they do not download it.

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

## Speak transcript

xAI charges for this step. The price is **$15 per 1,000,000 characters**. The command counts every character in the transcript, prints that count and the estimated cost in dollars, and asks `Continue? [y/N]` before it sends anything. Type `y` or `yes` to go ahead. Any other answer cancels: nothing is sent, no WAV is written, and the command exits 0.

Set your key in the environment. The CLI reads it and passes it to the xAI client. Do not commit the key.

```bash
export XAI_API_KEY="paste-your-key-here"
video-voice-replacer speak transcript.json voice.wav
```

If `XAI_API_KEY` is missing or blank, the command prints a short error and exits 1. It does not ask the cost question and it does not call xAI.

`voice.wav` places each line at the `start` time from the transcript. The gaps between lines are silence. The file lasts at least until the last segment's `end`. If a line's audio runs past the next line's start, the later line moves forward so no words are cut off, and the command prints a short warning.

`--mock-voice` is a free dry run. It does not read `XAI_API_KEY`, does not ask the cost question, and does not call xAI. It prints `Free dry run. No speech is sent to xAI.` and writes a stand-in WAV so you can see the timing.

```bash
video-voice-replacer speak transcript.json voice.wav --mock-voice
```

`--yes` skips the question for scripts. It still prints the character count and the estimated cost, and it still needs `XAI_API_KEY` unless you also pass `--mock-voice`.

```bash
video-voice-replacer speak transcript.json voice.wav --yes
```

The speech API is [xAI text-to-speech](https://docs.x.ai/developers/model-capabilities/audio/text-to-speech). This command uses the `eve` voice and asks for a WAV file.

## Replace audio

```bash
video-voice-replacer replace-audio input.mp4 voice.wav -o output.mp4
```

`output.mp4` keeps the picture from `input.mp4` and uses the sound from `voice.wav`. The picture is copied as-is. The voice is encoded as AAC audio, which is the compressed sound most video players expect inside an MP4 file. If `voice.wav` is shorter than the video, the rest of the picture stays. If `-o` points at the input video, the command prints an error and exits with status 1, and the input file is left unchanged. A missing file or an FFmpeg failure does the same: a short error on the screen and status 1.

## Tests

```bash
pytest
```

The tests build tiny videos and WAV files with FFmpeg on the fly, so you do not need to commit any media files. They pass a fake transcriber and a fake voice separator, so they do not download the Whisper model or the Demucs model.
