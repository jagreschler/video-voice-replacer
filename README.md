# video-voice-replacer

Replaces the speech in a video with a new AI voice, and keeps the original background (music, noise, other people).

## Pipeline

Run these in order. Each step is described again below.

```bash
video-voice-replacer extract-audio input.mp4 input.wav
video-voice-replacer separate-voice input.wav --voice voice.wav --background background.wav
video-voice-replacer transcribe voice.wav transcript.json
video-voice-replacer edit transcript.json
video-voice-replacer speak transcript.json new-voice.wav
video-voice-replacer replace-audio input.mp4 new-voice.wav -o output.mp4 --background background.wav --with-original voice.wav
```

`transcribe` can read `voice.wav` (speech only) or the original `input.wav`. `speak` writes a new voice and fits each spoken line to its original slot. `--no-fit-timing` leaves the spoken length alone. `replace-audio --background` mixes that new voice with `background.wav` and puts the mix in a copy of the video. `--with-original` is optional. It also mixes in `voice.wav` from `separate-voice`, quieter than the new voice, so you can hear whether the new voice stays in sync. Leave the flag off for the finished video. The picture stays as it was.

## Install

You need Python 3.12 or newer, and [FFmpeg](https://ffmpeg.org/) (the `ffmpeg` and `ffprobe` commands).

```bash
# macOS
brew install ffmpeg
brew install python-tk@3.12

# Ubuntu / Debian
sudo apt install ffmpeg python3-tk
```

Homebrew's Python does not include Tkinter, so `python-tk@3.12` supplies the window pieces the transcript editor needs, and it matches the Python 3.12 this project asks for.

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
video-voice-replacer transcribe voice.wav transcript.json
```

Pass `voice.wav` from `separate-voice`, or the original WAV from `extract-audio`. `voice.wav` is only the speech, which is the file to transcribe when you also kept a background.

`transcript.json` is a list of segments. Each segment has `start` and `end` in seconds, and `text` for the words spoken in that stretch. If the audio file is missing or cannot be read, the command prints a short error and exits with status 1. If transcription fails for another reason, the message names that reason and the command still exits with status 1.

The first run downloads the small Whisper `base` model (free, on this computer, no API key). Later runs reuse it. See `docs/features.md` for where the code and tests live.

## Edit transcript

```bash
video-voice-replacer edit transcript.json
```

A window opens with one row per segment. The time range is shown and cannot be edited. The words sit in a text field. Save writes those words back to the same file. The times stay the same. If the file is missing or is not a transcript, the command prints a short error and exits with status 1, and no window opens.

The window uses Tkinter, which is part of Python, though some installs leave it out. On Ubuntu or Debian, if Python says `tkinter` is missing, install it with `sudo apt install python3-tk`. On a Mac with Homebrew's Python, that error is `ModuleNotFoundError: No module named 'tkinter'`; install the matching pieces with `brew install python-tk@3.12`.

## List voices

xAI has several built-in voices. This command prints one line for each voice: the voice id, then the name. Custom voices you cloned are printed after those, under the heading `Custom voices`, in that same shape. If you have none, that heading is left out. If the custom list cannot be loaded, the built-in voices still print, followed by `Custom voices could not be loaded.` Listing is free. It does not ask a cost question, and it does not speak.

```bash
export XAI_API_KEY="paste-your-key-here"
video-voice-replacer voices
```

A line looks like `eve  Eve`. That is the voice id, two spaces, then the name. The id is the word you pass to `speak --voice`. The name is the label xAI gives that voice.

If `XAI_API_KEY` is missing or blank, the command prints a short error and exits 1. It does not call xAI. If xAI rejects the key, or the network fails, the command prints a short error and exits 1.

## Clone an existing voice

You can speak with a voice you cloned in the [xAI console](https://docs.grok.com/developers/model-capabilities/audio/custom-voices). Creating a voice through the API needs an Enterprise plan, so this program does not create one.

1. Run `separate-voice` to get `voice.wav` with just the speaker.

```bash
video-voice-replacer separate-voice input.wav --voice voice.wav --background background.wav
```

2. Trim it to 30–120 seconds of clean speech with one person.

```bash
ffmpeg -i voice.wav -ss 0 -t 90 clone-sample.wav
```

3. In the xAI console, create a custom voice and upload the clip (free, up to 30 voices, US only except Illinois). Then use the card's three-dot menu, Copy Voice ID.
4. Run `video-voice-replacer voices` to see it.
5. Run `video-voice-replacer speak transcript.json new-voice.wav --voice <your-id>` or `video-voice-replacer speak transcript.json new-voice.wav --voice "<voice name>"`.

Only clone a voice you have permission to use.

## Hear a sample of each voice

`voices` prints the names. This command lets you hear them. It speaks one short sentence in every built-in voice and saves each take as `<voice id>.wav`.

```bash
export XAI_API_KEY="paste-your-key-here"
video-voice-replacer sample-voices
```

The files go in a `voice-samples` folder inside `video-voice-replacer` in your home directory. The folder is created if it is missing. `--out-dir` writes them somewhere else. Each file is a normal WAV, with a real length in the header, so a player can open it.

```bash
video-voice-replacer sample-voices --out-dir voice-samples
```

The default sentence is `Hi, this is how I sound reading your video.` `--text` replaces it.

xAI charges for each new sample, at the same **$15 per 1,000,000 characters** as `speak`. Before it spends anything, the command prints how many voices still need a sample, the total characters (`length of the sentence` times that number of voices), and the estimated cost, then asks `Continue? [y/N]`. `y` or `yes` continues. Any other answer cancels: nothing new is written, and the command exits 0.

A voice that already has a WAV in that folder is skipped. The command prints `eve: already saved`, does not call xAI for it, and leaves that file alone. A different `--text` does not replace a file that is already there. The cost line counts only the voices that are still missing. If every sample is already there, it prints where they are, asks nothing, and exits 0. The next run is free.

`--force` speaks every voice again and replaces the WAVs that are already there. The cost line then counts every voice.

`--yes` skips the question for scripts. It still prints the count and the estimated cost, and it still needs `XAI_API_KEY` unless you also pass `--mock-voice`.

`--mock-voice` is a free dry run. It does not read `XAI_API_KEY`, does not ask the cost question, and does not call xAI. It writes stand-in WAVs for two voices, `eve` and `ara`, so you can try the command with no key. With no `--out-dir`, those files go in `~/video-voice-replacer/mock-voice-samples`, a different folder from the real samples, so a later real run does not skip a voice because a fake WAV is already there. Samples that are already in the folder you are using are still skipped, and `--force` still replaces them.

If one voice fails, the command prints a short line that names that voice and keeps going. The other WAVs are still written. The command exits 1 when any voice failed.

When it finishes, it prints the folder and this reminder:

```text
Pick one with: video-voice-replacer speak --voice <id>
```

Use the voice id from the file name. `eve.wav` is `--voice eve`.

## Speak transcript

xAI charges for this step. The price is **$15 per 1,000,000 characters**. The command counts every character in lines that still have words, prints that count and the estimated cost in dollars, and asks `Continue? [y/N]` before it sends anything. Type `y` or `yes` to go ahead. Any other answer cancels: nothing is sent, no WAV is written, and the command exits 0.

A line you cleared in `edit` (blank, or only spaces) is not counted and is not sent. That stretch of `new-voice.wav` stays silent, so the next line still starts at its own time. If every line is blank, the command prints `Every line is blank, so there is nothing to speak.` and exits 1. It does not ask the cost question and it does not call xAI.

Set your key in the environment. The CLI reads it and passes it to the xAI client. Do not commit the key.

```bash
export XAI_API_KEY="paste-your-key-here"
video-voice-replacer speak transcript.json new-voice.wav
```

If `XAI_API_KEY` is missing or blank, the command prints a short error and exits 1. It does not ask the cost question and it does not call xAI.

`--voice` picks which xAI voice speaks. Hear them first with `sample-voices`, then pass the voice id from the WAV file name. The default is `eve`, which is the voice this command used before `--voice` existed. The cost lines name that voice before the character count. For a 5-character transcript spoken as `ara`, they look like this:

```text
Voice: ara
5 characters
Estimated cost: $0.000075
Continue? [y/N]
```

```bash
video-voice-replacer speak transcript.json new-voice.wav --voice ara
```

xAI treats voice ids as the same regardless of capital letters, so `ara`, `Ara`, and `ARA` are one voice. You can also pass a custom voice's name, such as `--voice "Jason Narrator"`. Before the cost question, a real run resolves that value. An id match wins, including a custom voice id, and the cost line stays `Voice: <what you typed>`. If it is not an id, and exactly one custom voice has that name (capital letters and outer spaces do not matter), speak sends that voice's id. The cost line then shows the name and the id, for example `Voice: Jason Narrator (nlbqfwie)`. If two custom voices share the name, the command prints `More than one custom voice is named Jason Narrator: abc123xy, nlbqfwie. Use the id instead.` and exits 1. It does not ask about cost, and no WAV is written. Anything else still prints `Unknown voice: <id>. Run video-voice-replacer voices to see the choices.` and exits 1. If a list cannot be loaded, speak continues with the value you typed and asks the cost question as usual. `--mock-voice` does not check the list.

If xAI rejects the speech request, the message includes the short reason xAI sent, for example `xAI text-to-speech failed (400): text must not be empty`. A rejected API key still says `xAI rejected the API key.`

`new-voice.wav` places each line at the `start` time from the transcript. The gaps between lines are silence. The file lasts at least until the last segment's `end`.

By default, each spoken line is sped up or slowed so it lasts `end` minus `start`, the slot from the transcript. The pitch stays the same. A line already within about 5% of that slot is left alone. Speed stays between 0.8× and 1.35×, so the voice does not sound dragged out or rushed. If the line is still too long after that, the later line moves forward and the command prints a short warning, the same warning as before. A shift that would print as `0.0s` is left out. When speaking finishes, one summary line is printed, for example `Fitted 12 lines to the original timing (3 hit the speed limit).`

`--no-fit-timing` turns fitting off. Each line keeps the length the voice produced. Use it when you want to compare.

```bash
video-voice-replacer speak transcript.json new-voice.wav --no-fit-timing
```

Fitting runs with `--mock-voice` too, so you can try it with no key.

`--mock-voice` is a free dry run. It does not read `XAI_API_KEY`, does not ask the cost question, and does not call xAI. It also ignores `--voice`. It prints `Free dry run. No speech is sent to xAI.` and writes a stand-in WAV so you can see the timing.

```bash
video-voice-replacer speak transcript.json new-voice.wav --mock-voice
```

`--yes` skips the question for scripts. It still prints the voice, the character count, and the estimated cost, and it still needs `XAI_API_KEY` unless you also pass `--mock-voice`.

```bash
video-voice-replacer speak transcript.json new-voice.wav --yes
```

The speech API is [xAI text-to-speech](https://docs.x.ai/developers/model-capabilities/audio/text-to-speech). `voices` reads the built-in list from that API. `speak` asks for a WAV file in the voice you chose, or `eve` when you do not choose.

## Replace audio

```bash
video-voice-replacer replace-audio input.mp4 new-voice.wav -o output.mp4 --background background.wav
```

`output.mp4` keeps the picture from `input.mp4`. The sound is `new-voice.wav` mixed with `background.wav` (the file from `separate-voice`). The picture is copied as-is. The mix is encoded as AAC audio, which is the compressed sound most video players expect inside an MP4 file. The background keeps its original loudness. The new voice is turned up or down to match the original speaker. Pass `--loudness-reference voice.wav` (the clean voice from `separate-voice`) for best results. `--no-match-loudness` leaves the new voice at its own level. The mix lasts as long as the background, so a shorter new voice does not cut the rest of the picture's sound. If the new voice runs past the end of the background, the mix still stops there.

Without `--background`, the command replaces the whole sound track with the new voice alone:

```bash
video-voice-replacer replace-audio input.mp4 new-voice.wav -o output.mp4
```

`--with-original` mixes the original voice into that same output so both voices play at once:

```bash
video-voice-replacer replace-audio input.mp4 new-voice.wav -o output.mp4 --background background.wav --with-original voice.wav
```

`voice.wav` is the voice file from `separate-voice`. It is mixed at half the volume of the new voice, so you can still tell the two apart. The command prints `Original voice mixed in for checking sync.` Without the flag, the sound is unchanged. If that file is missing or cannot be opened, the command prints one error line and exits with status 1 before FFmpeg runs.

If `-o` points at the input video, the new voice file, the background file, or the original voice file, the command prints an error and exits with status 1, and that file is left unchanged. A missing file or an FFmpeg failure does the same: a short error on the screen and status 1. Nothing is left half-written.

## Tests

```bash
pytest
```

The tests build tiny videos and WAV files with FFmpeg on the fly, so you do not need to commit any media files. They pass a fake transcriber and a fake voice separator, so they do not download the Whisper model or the Demucs model.
