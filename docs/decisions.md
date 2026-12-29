# Decisions

## 2026-12-04 — Extract audio (0.1.0)

### pip, with a pyproject.toml file

Jason is new to Python, so the project uses pip. pip ships with Python and is the tool most tutorials use. uv is faster, but it is a second tool to learn before it pays off.

`pyproject.toml` is the standard project file. It names the project, requires Python 3.12+, and points the `video-voice-replacer` command at the CLI. The build backend is setuptools, which pip already knows how to run.

### src layout

The package lives in `src/video_voice_replacer/`. Tests then import the installed copy of the package. They cannot accidentally import a loose folder sitting next to the test files.

### subprocess, not an FFmpeg library

`ExtractAudio` runs the `ffmpeg` and `ffprobe` programs with `subprocess`. Those command-line tools are the stable interface, and they are already installed for the rest of this project. A Python wrapper would hide the same commands behind another dependency.

`ffprobe` checks for an audio stream first. A video with no audio then gets a short error. FFmpeg's own error text for that case is long and easy to misread.

### A tiny in-process event bus

When extraction finishes, `ExtractAudio` publishes `EVENT_AUDIO_EXTRACTED` on an `EventBus`. The name is past tense, which matches "this already happened." Later steps (transcribe, edit, re-voice, mux) can subscribe without this command calling them. The bus is a few lines in `events.py`. A framework would be overkill, and skipping events now would make the next steps call each other directly.

`event_bus` is a required keyword argument. The CLI creates the `EventBus` and passes it in. There is no module-level default bus, so a command cannot publish on a bus the caller did not provide. There is no mixin.

### Boolean checks in tests

PEP 8 says not to write `value == False`. Tests use `not path.exists()` instead.

### Test helpers

`tests/media_probe.py` asks ffprobe how long a file is and whether it has an audio stream. `tests/sample_videos.py` runs ffmpeg to build the tiny videos the fixtures use. `tests/__init__.py` is empty on purpose: it makes `tests` a package so the tests can import those helpers. pytest is configured with `pythonpath = ["."]` so that import works. The program itself is still imported from the installed package.

### Git flow

This repository uses [git flow](https://www.atlassian.com/git/tutorials/comparing-workflows/gitflow-workflow). Feature branches come off `develop` and merge back into it, and `main` only gets releases. CI runs on pushes to both `main` and `develop`.

### One command class per step

`ExtractAudio` takes `video_path`, `output_path`, and `event_bus` as keyword arguments and does the work in `call()`. The CLI only parses arguments, creates the bus, and calls that method. `main` returns that result directly. argparse already requires the `extract-audio` subcommand, so there is no second return for a missing command. Tests call the same method, so they do not depend on the wording of the source code.

## 2026-12-05 — Transcribe speech

### faster-whisper, on this computer

`WhisperTranscriber` uses the `faster-whisper` package and its `base` model. faster-whisper is a local copy of OpenAI's Whisper speech-to-text model. It runs on the CPU (`device="cpu"`, `compute_type="int8"`), so this step does not need a graphics card, an account, or a paid API. The first transcribe downloads the model files. Later runs reuse them.

`faster-whisper` 1.2.1 reads the WAV through PyAV, the `av` package. That release asks PyAV to ignore broken metadata. PyAV 19 removed the option, so transcription crashes on every file. The project also depends on `av>=11,<19`, which keeps a PyAV that still accepts the option. A later faster-whisper release can drop that upper bound.

Whisper's result is a list of segments. A segment is one stretch of speech: `start` and `end` are seconds from the beginning of the audio, and `text` is the words spoken in that stretch. Step 3 edits that text. Step 5 needs the times so the new voice lines up with the picture. One Whisper segment can hold several sentences, so the class does not copy that segment as one line. It asks for a time on every word and splits those words into one `TranscriptSegment` per sentence. That rule is in the later decision "One transcript line per sentence". If PyAV says the data is not audio, the class raises `AudioUnreadable`. It does not sort the segments, write the file, or publish an event.

Tests never construct a real `WhisperModel`. `tests/conftest.py` sets `HF_HUB_OFFLINE` for every test, so pytest cannot download the model. The transcriber tests swap in a fake model. A real transcribe is a manual run, not part of CI.

### The transcriber is injected

`TranscribeSpeech` takes `transcriber` as a keyword argument, the same way it takes `event_bus`. The CLI builds a `WhisperTranscriber` and passes it in. Tests pass an object with a `transcribe` method that returns prepared segments. The command writes every segment to JSON in time order, then publishes `EVENT_SPEECH_TRANSCRIBED` on the bus it was given. The command does not choose a speech engine, and the tests do not need the model.

A missing file and a file that cannot be opened say the audio cannot be read (a missing file says it does not exist). `AudioUnreadable` from the transcriber is passed through unchanged. Any other failure, such as a model download, running out of memory, or a bug, raises `TranscriptionFailed`. The message is `Could not transcribe <path>: <reason>`. The CLI prints that message and exits 1. It does not describe those failures as a bad audio file.

### Command dispatch

`COMMAND_RUNNERS` maps each subcommand name to the function that runs it. `main` looks up the name in its own variable, then calls that function with the parsed arguments. Adding a later step is a new parser and one new entry in the table. `main` does not grow a branch per command.

### Engine errors stay in the engine

`TranscribeSpeech` does not import PyAV and does not know which speech engine it was given. `WhisperTranscriber` is the place that turns PyAV's invalid-data error into `AudioUnreadable` ("Could not read this audio file"). The command and the CLI only see that message.

### The transcript file

The file is a JSON list, written as UTF-8. Each item has `start`, `end`, and `text`. An audio file with no speech still writes `[]`, and the event is still published, because "nothing was said" is a finished transcript.

## 2026-12-04 — Edit transcript

### Tkinter, the window that ships with Python

The editor is a Tkinter window. Tkinter is Python's standard GUI library. It draws windows on the screen. Tkinter is part of Python's standard library, so it is not a project dependency, but some Python installs (Ubuntu/Debian, Homebrew on macOS) ship it as a separate system package. Jason runs `video-voice-replacer edit transcript.json` with the same Python he already has. On Ubuntu and Debian that package is `python3-tk`. On macOS with Homebrew it is `python-tk@3.12`.

A widget is one control in that window. Each segment is a row: a label widget shows the time range (for example `0:02.4 to 0:05.1`), and an entry widget holds the words. The label is read-only. The entry can be edited. Save is a button widget.

### The view stays thin

`TranscriptEditor` only builds the widgets and, when Save is clicked, reads the text now in each entry. It does not turn segments into JSON and it does not publish an event. It creates a `SaveTranscript` command (`output_path`, `segments`, `event_bus`) and calls it. `SaveTranscript` writes the file and then publishes `EVENT_TRANSCRIPT_SAVED`. That command does not import Tkinter. The start and end on each segment stay the ones loaded from the file. Only the text comes from the entries.

`write_transcript` is the one place that writes the JSON list of `start`, `end`, and `text`. `TranscribeSpeech` and `SaveTranscript` both call it, so the file from either step has the same shape. `read_transcript` loads that file back into `TranscriptSegment`s. A missing file and a file that is not that list raise `TranscriptUnreadable`. The CLI prints the message and exits 1. It does not open the window.

The GUI tests build the window under a display. One edits an entry, clicks Save, and reads the file. Another saves into a folder that does not exist. CI installs `xvfb` and runs pytest with `xvfb-run`, which is a fake screen. With no display, those tests skip.

### Tkinter loads only for edit

`cli.py` does not import the editor when the program starts. `extract-audio` and `transcribe` never load Tkinter, so those commands still run when the window pieces are missing. The import is inside `run_edit` in `edit_command.py`, after the transcript has been read. A bad file still prints an error and exits 1, and it does not load Tkinter.

### A failed save stays on screen

`SaveTranscript` lets `OSError` through when the folder is missing or the file cannot be written, and it does not publish `EVENT_TRANSCRIPT_SAVED`. `TranscriptEditor.save` catches only that error and sets the status label to `Could not save: <reason>`. Any other error is still a bug and is not hidden. Editing a field after a successful save clears the "Saved" label.

## 2026-12-04 — Speak transcript

### A cost prompt before every paid call

xAI charges for text-to-speech by the character. The price on the [pricing page](https://docs.x.ai/developers/models/text-to-speech) is $15 per 1,000,000 characters. That rate lives in one place: `DOLLARS_PER_MILLION_CHARACTERS` in `speech_cost.py`. `estimate_speech_cost` adds up `len` of every segment's text and multiplies. Python's `len` counts characters, which is the same unit xAI bills.

`SpeakTranscript` asks a `confirmer` before it synthesizes anything. The CLI confirmer prints the character count and the estimated dollars, then asks `Continue? [y/N]`. `y` and `yes` (any capitalization, surrounding spaces ignored) continue. Anything else returns false. The command then writes nothing, publishes nothing, and the CLI prints `Cancelled.` and exits 0. Tests pass their own confirmer, so they never read stdin. `--yes` uses a confirmer that records the same cost lines and returns true, for scripts that should not stop and wait.

The CLI reads `XAI_API_KEY` with `os.environ.get` and passes that raw value into `BuildSpeechClient`. Only that command strips the key and rejects a missing or blank one. The error is printed and the program exits 1 before the cost prompt. `SpeakTranscript` never reads environment variables.

### The xAI adapter is the only HTTP

`XaiSpeechClient.synthesize(text)` is the only code that talks to xAI. It POSTs JSON to `https://api.x.ai/v1/tts`, documented at [Text to Speech](https://docs.x.ai/developers/model-capabilities/audio/text-to-speech). The body sends the segment text, `voice_id` `eve` (the documented default voice), `language` `en`, and `output_format` with codec `wav` at 24000 Hz. Wav is the lossless format the docs recommend when you are going to edit the audio. 24000 Hz is the rate they recommend for most speech. The response body is the raw WAV bytes.

That endpoint does not take a model name. Speech-to-speech is a different API (`wss://api.x.ai/v1/realtime`) and does name models such as `grok-voice-latest`. This step does not call it.

The official examples use the third-party `requests` package. This project uses `urllib` from the Python standard library instead, so speaking does not add a dependency. HTTP errors and network failures become `SpeechFailed` inside the adapter. A 401 or 403 says the key was rejected. The command and the CLI never import `urllib`.

### Silence fills the gaps

Each segment is synthesized on its own, in transcript order. `build_wav_timeline` then builds one WAV. It starts from silence long enough to reach the later of two times: the last segment's `end`, and the end of whatever audio was placed. Each clip is copied in at that segment's `start` time, unless the previous clip is still playing (see the overrun rule below). Samples that no clip covers stay zero, so the pauses between lines are silence. The file is written in one shot. `EVENT_SPEECH_SYNTHESIZED` is published only after that write. If the confirmer says no, the client is never called and the file is never created.

### A long line pushes the next line

A synthesized clip can be longer than the slot in the transcript. Copying the next clip on top of that audio would cut the first line's words off. `build_wav_timeline` never overwrites. If a clip would start before the previous clip ends, it starts immediately after the previous clip instead. The gap that was lost is a `LineShift`: the `start` is the transcript time of the line that ran long, and `seconds` is how far the later line moved. `SpeakTranscript.call` returns that timeline when the file is written, and `None` when the confirmer says no. The CLI stores the result in `timeline` and checks `if timeline is None`. It prints one short warning per shift, for example `Line at 0:05.1 ran long; later lines shifted by 0.8s.` Lines that still fit keep their original start times.

### One clock for the editor and the warning

The editor and the overrun warning both show a time as `0:05.1`. The formatting is `format_time_label` in `time_label.py`. The editor imports Tkinter, so the shared function does not live there. Speaking a transcript does not import Tkinter.

### The command only orchestrates

`SpeakTranscript` reads the transcript, estimates the cost, asks the confirmer, synthesizes each line, asks for a timeline, writes the file, and publishes the event. It does not parse WAV bytes. Reading and writing those bytes is `wav_file.py` (`WavClip`, `read_wav_clip`, `encode_wav`). Placing the clips on the clock is `wav_timeline.py` (`build_wav_timeline`). The yes/no cost question is `cost_prompt.py`: `confirm_speech_cost` and `accept_speech_cost`. Both print `Voice: <label>` through `print_cost_summary`. `speak_command.py` reads the API key, picks one of those confirmers, and prints `Cancelled.` or the shift warnings. The same exit path returns 0 once.

### One place chooses the voice client

`BuildSpeechClient` is the only code that decides between `XaiSpeechClient` and `MockSpeechClient`, and the only code that decides a key is missing or blank. `run_speak` builds that command from `mock_voice` and the raw environment value, unless a test passed one into `main`. `main` forwards that factory as an argument. It is not a field stuck onto the parsed command line. Speak is the one command that is not looked up in `COMMAND_RUNNERS`, because that table's runners take only the parsed arguments. The other commands still do. Mock mode does not need a key. Tests pass their own factory into `main`, so they do not replace a module name to swap the client.

`--mock-voice` turns mock mode on for a free dry run. The CLI prints `Free dry run. No speech is sent to xAI.` and uses `accept_free_speech`, which answers yes without printing a cost or asking `Continue?`. Skipping the question is simpler than showing a $0 estimate for audio that is never billed. Without the flag, a missing key still exits 1 before the prompt.

## 2026-12-05 — Thin CLI

Each subcommand's runner lives in its own module next to the domain command: `extract_audio_command.py`, `transcribe_command.py`, `edit_command.py`, and `speak_command.py`. The `_command` name keeps the runner apart from the domain file (`extract_audio.py` is the command class; `extract_audio_command.py` is the CLI function that builds it and prints errors). A `cli_commands` package would be a second folder for four short functions. The package is already one flat list of modules, so these four stay in that list.

`cli.py` keeps `main`, `console_main`, the argparse parser, and the dispatch table. `speak_command.py` also builds the default speech factory and chooses the confirmer, because only speak needs those. `main(arguments=None, *, build_speech_client=None)` is unchanged: a test can still pass a factory in, and `main` hands it to `run_speak`.

## 2026-12-05 — Smaller files

`wav_timeline.py` was doing two jobs. One job turns WAV bytes into samples and samples back into WAV bytes. The other job places those samples on the transcript clock. Those jobs now live in two files. `wav_file.py` owns the bytes: `WavClip`, `read_wav_clip`, and `encode_wav`. `wav_timeline.py` owns the clock: `LineShift`, `WavTimeline`, `build_wav_timeline`, `format_line_shift`, and `_require_same_format`. The timeline file imports `encode_wav` from `wav_file.py`. `SpeakTranscript` imports `read_wav_clip` from `wav_file` and `build_wav_timeline` from `wav_timeline`. Nothing about how a clip is read or how a line is placed changed.

The CLI tests were one long `tests/test_cli.py`. Each command's tests now sit in a file named like that command module: `test_extract_audio_command.py`, `test_transcribe_command.py`, `test_edit_command.py`, and `test_speak_command.py`. The test functions moved as they were. `_MockVoiceFactory` and `_count_marker` are only used by the speak tests, so they moved with those tests. No helper was needed by two files, so none was pulled into a new module. The test that runs extract and transcribe together, to show Tkinter is not imported, stays in `test_cli.py`. That test is about `main`, not about one command.

Smaller files are easier to open and read. A test file that matches the command file is easier to find.

`encode_wav` has no leading underscore. `wav_timeline.py` imports it, so it is a function of `wav_file.py`, not a helper hidden inside that file. `test_confirm_speech_cost_accepts_only_yes` lives in `tests/test_cost_prompt.py`. It tests `confirm_speech_cost` in `cost_prompt.py`. It is not a test of the speak command.

## 2026-12-05 — Replace the video audio

### Copy the picture

`ReplaceVideoAudio` writes a new MP4. The picture is copied with `-c:v copy`. A codec is the way the picture or the sound is stored. Copying keeps the original video codec and the original frames. Encoding the picture again would take longer and change the pixels.

### AAC for the new voice

The new voice arrives as a WAV file. WAV is uncompressed audio, which is a useful format while the voice is still being built. A video file people can play usually stores its sound as AAC. AAC is a compressed audio codec. This step encodes the WAV to AAC with `-c:a aac`.

`-map 0:v:0` selects the picture from the original video. `-map 1:a:0` selects the sound from the new WAV. Muxing means putting those two streams into one file. The original sound is left out of that file.

### The whole picture stays

The new voice can be shorter than the video. The output still holds every frame of the picture. FFmpeg's `-shortest` flag ends the file when the shorter input ends, which would drop the rest of the picture, so this command leaves that flag off. The copied video stream runs to its original end. When the voice ends first, the later frames simply have no new audio.

### A different output file

The command refuses when the output path is the input video. The check treats two spellings of one path, a symlink to the input, and a hard link to the input as the same file. The input bytes stay as they were. FFmpeg starts only after that check. `-y` lets a later run replace a different output file.

### Failures

A missing `ffmpeg` program raises `MissingFfmpeg`. A missing video or a missing voice says that file does not exist. Any other FFmpeg failure raises `AudioReplaceFailed` and includes FFmpeg's own last line. A half-written output file is removed. `EVENT_VIDEO_AUDIO_REPLACED` is published only after the new file is written. The functions that start FFmpeg and build that message live in `ffmpeg_runner.py`.

## 2026-12-05 — Shared FFmpeg runner

Starting FFmpeg first lived inside `extract_audio.py`. The replace step then had to import that module just to run the same program, and both files kept their own copy of the failure sentence and the half-written-file cleanup. `run_command`, `read_failure_message`, and `remove_partial_output` now live in `ffmpeg_runner.py`. Extract and replace import them from there. Neither command imports the other.

`read_failure_message` takes `prefix` as a keyword argument. Extract passes `Could not read this video`. Replace passes `Could not replace the audio in this video`. The rest of the sentence is the file path, plus FFmpeg's last line when FFmpeg printed one. The words a person sees stay the same. The function names have no leading underscore because other modules import them.

## 2026-12-05 — Audible mock voice

### A sine tone instead of a flat sample

`MockSpeechClient` used to fill each line with one constant sample value. That value was a marker so tests could tell one line from the next. A constant value is direct current. The speaker cone does not move, so the WAV is silent. Jason ran `speak --mock-voice` on a real clip and heard nothing.

Each line is now a sine wave, about 440 Hz, lasting 0.4 seconds, at a moderate volume that does not reach the top of the 16-bit range. The first and last few milliseconds ramp the volume down to zero so the tone does not click. The next line uses a higher pitch, so two beeps in a row are easy to tell apart. The file is still 16 kHz, mono, 16-bit. `synthesize` still returns WAV bytes, and the client still records `texts`.

The flat markers are gone. A tone cannot also be one constant sample, and the tests now check that a clip is loud, that it crosses zero, and that each beep sits at its line's start. A free run can be played: each beep lands where that spoken line starts.

Those sample checks share `tests/audio_probe.py`, the same way other tests share `tests/media_probe.py`.

## 2026-12-05 — One transcript line per sentence

Whisper can return one segment that holds several sentences. Jason transcribed a 30 second clip and got a single segment, from 0.0 to 11.44, whose text was four sentences: "We've got a baby sister right there you see that white car. What the heck don't try it out. No way no way. This is a joke". Speak then voiced that whole stretch as one clip starting at 0:00. The later sentences did not line up with when they were spoken, so the new voice drifted out of sync.

`WhisperTranscriber` now calls faster-whisper with `word_timestamps=True`. Each word comes back with its own start, end, and text. The adapter copies those into `TranscriptWord` objects in `transcript_word.py`. `split_into_sentences` in `sentence_splitter.py` turns the words into `TranscriptSegment`s. A word that ends in `.`, `?`, or `!` ends a sentence. Trailing quotes and spaces are ignored when looking for that mark, so a word such as `car."` still ends the sentence. The line starts when its first word starts and ends when its last word ends. The text is the words joined, with extra space trimmed off. Words left over with no ending mark become one last line. No words means no lines.

The JSON file is still a list of `start`, `end`, and `text`. Edit, speak, and replace keep working on that list.

The splitter does not import faster-whisper. Tests build plain `TranscriptWord`s, so they never load the Whisper model.

## 2026-12-05 — Separate the voice from the background

The finished video has to keep the original background (music, noise, other people) and change only the voice. `replace-audio` still swaps the whole sound track. This step does not change that command. It only splits the extracted WAV into two files so a later step can lay a new voice over the background.

### Demucs, on this computer

`VoiceSeparator` uses the `demucs` package (4.1 or newer) and its `htdemucs` model. Demucs is a free local source-separation model. It does not need an account or a paid API. `htdemucs` is the model's usual default. It splits a mix into four stems: drums, bass, other, and vocals.

The command only wants two files. That is the same choice as Demucs's `--two-stems=vocals` with the default "add" method: the voice file is the vocals stem, and the background file is drums plus bass plus other. Four files would have to be added back together before the new voice could sit on the background. Doing that add here means the next step has one background WAV.

The separator does not print Demucs's progress bar. The first run downloads the `htdemucs` weights from the Hugging Face repo `adefossez/HTDemucs`. That file (`955717e8.safetensors`) is about 80 MB. Installing Demucs also installs PyTorch, and that wheel is the large download (on the order of a gigabyte). The weights are a separate download the first time `separate-voice` actually runs.

### Float WAVs keep the original loudness

Demucs's `save_audio` defaults to 16-bit PCM and `clip="rescale"`. Rescale divides the whole stem down when any sample peaks over full scale. The background is the sum of drums, bass, and other, so that sum often peaks over 1.0, and the saved background would be quieter than the mix it came from.

`save_audio(..., as_float=True, bits_per_sample=32, clip="none")` turns off that rescale, but Demucs 4.1 still runs `wav.clamp(-1, 1)` inside its float WAV writer. A sample of 1.5 would be stored as 1.0. `write_float_wav` in `float_wav_writer.py` writes the 32-bit float WAV: format code 3 (IEEE float), no rescale and no clamp. A stem that peaks at 1.5 is stored as 1.5. `VoiceSeparator` calls that function and does not know the RIFF layout. FFmpeg reads the file (`pcm_f32le`). `replace-audio` already passes the WAV path to FFmpeg, so the later mix can use these files without a change to that command.

### The device lives in one place

`SeparationDevice.call` returns `mps` when `torch.backends.mps.is_available()` is true, and `cpu` otherwise. MPS is the GPU on Apple Silicon. A Linux machine, and a Mac without that GPU, stays on the CPU. `VoiceSeparator` takes `separation_device` as an optional keyword and asks it once. Tests pass their own object, so they do not look at the real machine.

If separation on `mps` raises, the command tries the same file once on `cpu`. A failure that already happened on `cpu` is not tried again. The check for the GPU is only inside `SeparationDevice`. The separator does not read environment variables to pick a device.

### The separator is injected

`SeparateVoice` takes `separator` as a keyword argument, the same way it takes `event_bus`. The CLI builds a `VoiceSeparator` and passes it in. Tests pass an object with a `separate` method that returns a `SeparatedStems` (`voice_wav` and `background_wav` bytes). The command writes those bytes to the two paths, then publishes `EVENT_VOICE_SEPARATED` with `audio_path`, `voice_path`, and `background_path`. The command does not import Demucs, and the command tests do not load the model.

`VoiceSeparator` turns Demucs's `LoadAudioError` into `AudioUnreadable` ("Could not read this audio file"). If that error says FFmpeg is not installed, it raises `MissingFfmpeg` instead, the same sentence extract-audio uses. Any other failure, such as a model download or running out of memory, becomes `VoiceSeparationFailed`: `Could not separate the voice in <path>: <reason>`. The CLI prints that message and exits 1.

A missing file and a file that cannot be opened are rejected before Demucs is called. If the voice path and the background path are the same file, or either one is the input WAV, the command raises `OutputMatchesInput` and does not separate. A failure while writing the second file deletes the first file, so a failed run does not leave a voice WAV without its background.

Demucs is imported inside `VoiceSeparator`, and the CLI imports that class only when `separate-voice` runs. The other commands do not load PyTorch.

### Tests do not download the weights

`tests/conftest.py` sets `HF_HUB_OFFLINE` for every test, which blocks the Hugging Face download. The separator tests replace `demucs.api.Separator` with a fake that returns tensors, so they never construct the real model. A test that runs real `htdemucs` is skipped unless `RUN_REAL_DEMUCS=1`. CI does not set that, so CI does not download the weights.

## 2026-12-05 — Mix the background under the new voice

`replace-audio` takes an optional `--background background.wav`. That file is the one `separate-voice` wrote: everything except the old voice. The command mixes it with the new voice and puts that one track in the copy of the video. The picture is still copied. The mix is encoded as AAC. Without `--background`, the command still replaces the whole sound track with the new voice alone.

### normalize=0

FFmpeg's `amix` filter mixes the two sounds. By default it divides each input by the number of inputs. Two inputs means each one is cut in half, so the background would come out about 6 dB quieter than the file `separate-voice` saved. That file is a 32-bit float WAV so the background can keep its original loudness. `amix=inputs=2:normalize=0` turns the division off. Each input keeps the level it already has.

`dropout_transition=0` turns off the two-second volume ramp `amix` otherwise uses when one input ends. The new voice is often shorter than the background. With the ramp left on, the background level would move as the voice ended. With it off, the background stays flat for the whole mix.

### The background picks the length and the format

The background is the first input to `amix`, and `duration=first` ends the mix when that input ends. `separate-voice` writes the background as long as the original audio, which is the length of the picture. The new voice may be shorter. The mix still lasts as long as the background, so the soundtrack lasts as long as the video. If a spoken line ran long and the new voice is longer than the background, the mix still stops with the background. The file does not grow past the picture.

The new voice may also use a different sample rate or channel count. The mock voice is 16 kHz mono. A video's background is often 48 kHz stereo. Before the mix, the voice is converted to the background's sample rate and channel layout. The background itself is not resampled, so that conversion does not change its loudness. Some WAV files, including the 32-bit float files from `separate-voice`, do not name a channel layout. FFmpeg then reports the layout as `unknown`. In that case the channel count is used: one channel is mono, and two channels are stereo. More than two channels with no layout is refused, because there is no safe name to convert the voice into. The message is `Only mono or stereo backgrounds are supported`. A file that already names a layout, such as `5.1`, keeps that layout.

### Failures

A missing background file says that file does not exist, and the command exits 1. Nothing is written. The output path cannot be the input video, the new voice file, or the background file. The same path, a symlink, or a hard link all count as the same file. Overwriting the new voice would destroy the audio the command was about to mix in, so that case says `The output path is the same as the new voice audio`. A failed mix deletes a half-written video. `EVENT_VIDEO_AUDIO_REPLACED` includes `background_path` when a background was used. Without one, the event payload is the same three paths as before.

`AudioFormatProbe` reads the sample rate and channel layout with ffprobe and returns an `AudioFormat`. `ReplaceVideoAudio` asks for that format and passes it into `BuildReplaceAudioCommand`. The builder only assembles the FFmpeg argument list. It does not run ffprobe. `ReplaceVideoAudio` still checks the paths, runs that command, and publishes the event.

### Tests grouped by what they check

The replace-audio tests were two long files. The functions moved as they were. `test_replace_video_audio.py` is the voice-only happy path. `test_replace_video_audio_mix.py` is the background mix. `test_replace_video_audio_guards.py` refuses an output that is the input video, the new voice, or the background. `test_replace_video_audio_failures.py` covers a missing or unreadable file and a missing ffmpeg. `test_replace_audio_command.py` writes the video and mixes a background. `test_replace_audio_command_errors.py` is the CLI error reports. `talking_video` and `speech_audio` were already shared from `tests/conftest.py`. The mix fixture and the voice-only fixture stay in the one file that uses them.

## 2026-12-05 — Choose an xAI voice

`speak` used to send one voice, `eve`, every time. xAI has a list of built-in voices, and the person running the command should be able to see that list and pick one.

### Listing voices is free

`video-voice-replacer voices` prints one line per built-in voice: the voice id, two spaces, then the name. The id is what `--voice` accepts. The name is the label xAI shows for that id. The list comes from `GET https://api.x.ai/v1/tts/voices`, documented on the [Text to Speech](https://docs.x.ai/developers/model-capabilities/audio/text-to-speech) page. The response is JSON, `{"voices": [{"voice_id": ..., "name": ...}, ...]}`. The command prints the voices in the order xAI sent them. It does not sort them and it does not keep a copy of the list in this project, because xAI can add a voice without a release here.

Listing does not synthesize speech, so xAI does not charge for it. There is no cost question. The command still needs `XAI_API_KEY`, the same way `speak` does. A missing or blank key prints `Set XAI_API_KEY to your xAI API key.` and exits 1 before any request is built. A 401 or 403 says the key was rejected. A network failure says xAI could not be reached. Both exit 1.

### The catalog is injected

`XaiVoiceCatalog` is the only code that calls the voices URL. It uses `urllib` from the standard library, the same choice `XaiSpeechClient` made so this step does not add a package. `ListVoices` takes that catalog and an `event_bus` as keyword arguments and does the work in `call()`. Tests pass an object with a `list_voices` method, so they never open a socket. The CLI builds the real catalog only after the key check, then prints each returned voice. `EVENT_VOICES_LISTED` is published after a successful list, with `voice_ids`. A failure raises `SpeechFailed` and publishes nothing. `SpeakTranscript` still does not know how to list voices. `XaiSpeechClient` is still the only code that POSTs speech.

`run_list_voices` lives in `list_voices_command.py`. `cli.py` adds the `voices` parser and one `COMMAND_RUNNERS` entry. `main` does not grow a branch for this command, because the runner only needs the parsed arguments.

### speak --voice

`--voice` sets the voice id sent as `voice_id` in the text-to-speech POST. The default is still `eve`, so a command that does not pass `--voice` behaves as it did before. `XAI_TTS_VOICE_ID` remains that default. The request uses the id it was given instead of always reading the constant inside `synthesize`. `BuildSpeechClient` passes the id into `XaiSpeechClient`. `SpeakTranscript` passes that text to the confirmer as `voice_label`. `confirm_speech_cost` and `accept_speech_cost` print `Voice: <label>` through `print_cost_summary`, on its own line before the character count, so the cost question names the voice you are about to buy. `--yes` prints that same line and still skips the question.

xAI compares voice ids without caring about capital letters. `eve`, `Eve`, and `EVE` are one voice. This command does not rewrite the id. It sends the letters you typed, and the cost line shows those same letters.

A 404 from the speech API means xAI does not know that voice id. The message is `Unknown voice. Run video-voice-replacer voices to see the choices.` The CLI prints it and exits 1. No WAV is written. Other HTTP failures keep the messages they already had.

`--mock-voice` still skips the key, the cost question, and xAI. It does not read `--voice`. The dry-run sentence stays the same, and the cost line that names a voice is not printed, because nothing is billed and no xAI voice is used.

The `--voice` default in the parser is `XAI_TTS_VOICE_ID`, the same constant the speech client uses, so the word `eve` is not written a second time. A missing or blank key is checked in one function, `require_api_key`. `BuildSpeechClient` and `run_list_voices` both call it, and both still tell the user `Set XAI_API_KEY to your xAI API key.` If the voices response is not a list the catalog can read, including JSON that is not valid, it raises `SpeechFailed` with `xAI sent back a voice list I couldn't read. Try again in a minute.` The CLI prints that line and exits 1. It does not show a traceback. The `--voice` checks live in `tests/test_speak_voice.py`, and the fake HTTP body, mock voice factory, and hello transcript each have their own file under `tests/`.

## 2026-12-05 — WAV length comes from the bytes

xAI streams the speech WAV. While those bytes are still arriving, the file does not know how long the audio will be. The RIFF size and the data size in the header are a placeholder, `0xFFFFFFFF`, which means "unknown." Python's `wave` module treats that number as a real length. `getnframes()` then reports about two billion frames for a short clip. `build_wav_timeline` would build a timeline that long, and writing the WAV header would crash, because a length in a WAV file has to fit in 32 bits.

`read_wav_clip` reads every frame that is actually in the file. The frame count is `len(frames) // (sample_width * channel_count)`. The header's frame count is not used. A finished WAV, whose header already matches its audio, still gets the same count.

## 2026-12-05 — Hear a sample of each voice

`voices` prints the ids. `sample-voices` speaks one sentence in each of those voices and saves a WAV named after the voice id, so you can listen before `speak --voice`. The default sentence is `Hi, this is how I sound reading your video.` `--text` replaces it.

The files stay on disk. A real run uses `~/video-voice-replacer/voice-samples` (`Path.home()` plus those two names). `--mock-voice` uses `mock-voice-samples` in that same home folder, so a fake WAV is not saved as a real sample. `--out-dir` chooses another folder. The folder is created when a sample is about to be written. If `<voice id>.wav` is already there, that voice is skipped: no speech request, and the line `eve: already saved`. The cost question counts only the voices that still need a file. The character total is the length of the sentence times that number of voices, at the same $15 per 1,000,000 characters as `speak`. If every sample is already saved, the command says so, prints the folder, asks nothing, and exits 0. `--force` speaks every voice again and replaces the files. `--yes` prints the cost and skips the question. Cancelling writes nothing new and exits 0.

`--mock-voice` skips the key, the cost question, and xAI. It uses a fixed list of two voices, `eve` and `ara`, and `MockSpeechClient` writes the WAVs into the mock folder. The dry-run sentence is printed only when a sample is about to be written. A folder that already has every sample stays quiet and free. Tests pass their own catalog into `SampleVoices`, the same way `ListVoices` tests pass a catalog.

One voice can fail, for example a 404. The command prints a short line that starts with that voice id and keeps going. The other WAVs are still written. `EVENT_VOICE_SAMPLED` is published only after a WAV is written, with `voice_id` and `output_path`. The command exits 1 if any voice failed. It then prints the folder and `Pick one with: video-voice-replacer speak --voice <id>`.

`SampleVoices.call` lists the voices, skips files that are already saved, asks the confirmer, then speaks. The CLI in `sample_voices_command.py` checks the key with `require_api_key`, builds `XaiVoiceCatalog` or the fixed mock list, and builds one speech client per voice. A missing key still prints `Set XAI_API_KEY to your xAI API key.` and exits 1 before any request. A catalog failure uses the same messages as `voices`.

## 2026-12-06 — Sample voices, after review

### Mock samples stay out of the real folder

`--mock-voice` with no `--out-dir` used to write `eve.wav` and `ara.wav` into `~/video-voice-replacer/voice-samples`. The next real run saw those files and skipped the voices, so the fake audio was treated as a saved xAI sample. Mock mode now defaults to `~/video-voice-replacer/mock-voice-samples`. `--out-dir` still chooses the folder when you pass one. A real run with no `--out-dir` still uses `voice-samples`.

### A sample WAV has a real length

xAI streams the speech WAV, and the RIFF and data sizes in that header are the placeholder `0xFFFFFFFF`. `speak` already turns those bytes into a timeline with `read_wav_clip`, which counts the frames that were actually read. A sample was being saved as the raw bytes, and a player such as QuickTime can refuse that file. `SampleVoices` now reads the clip and writes it again with `encode_wav`, the same writer the timeline uses. The saved file has the true sizes. Python's `wave` module then reports the real frame count.

### Skip and failure are events

`SampleVoices` does not print. A voice that already has a file publishes `EVENT_VOICE_SAMPLE_SKIPPED` with `voice_id` and `output_path`. A voice that fails publishes `EVENT_VOICE_SAMPLE_FAILED` with `voice_id` and `message`. `EVENT_VOICE_SAMPLED` is still only for a file that was written. The CLI subscribes two small handlers. They print the same lines as before: `eve: already saved` and `eve: <message>`.

### One cost printer and one speech client

`print_cost_summary` prints the heading, the character line, and the dollar line. `ask_to_continue` prints `Continue? [y/N]` and returns the answer. The confirm functions call both. `accept_speech_cost` and `accept_sample_cost` call only the printer. `speak` prints `Voice: <label>` as the heading. `sample-voices` still prints `1 voice` or `N voices`. The words a person sees stay the same.

`BuildSpeechClient` is the only place that chooses `MockSpeechClient` or `XaiSpeechClient`. The voice id is set when the builder is created, and `call()` takes no arguments. `speak` builds one client for the voice it parsed. `sample-voices` builds one `BuildSpeechClient` per voice through `VoiceSpeechClients`. A missing or blank key still fails through `require_api_key`.

Bytes that are not a WAV, including a file that ends early, become `SpeechFailed` inside `read_wav_clip`, with `xAI sent back audio I couldn't read.` `SampleVoices` already treats `SpeechFailed` as one voice failing, so the other samples are still saved and the run does not end in a traceback.

## 2026-12-05 — Homebrew Python and Tkinter

Homebrew's `python@3.12` is built without Tkinter. `video-voice-replacer edit` then stops with `ModuleNotFoundError: No module named 'tkinter'`. The README tells macOS readers to run `brew install python-tk@3.12`. That formula matches Python 3.12, which is what `pyproject.toml` requires (`requires-python = ">=3.12"`) and what the README asks for. It is still the standard library. It is not a dependency line in the project.

## 2026-12-06 — Blank lines, unknown voices, and quiet shifts

Jason cleared the words of the first two transcript lines in `edit` to drop a voice he did not want. `speak` still sent those empty strings to xAI. xAI answered `400`, the command printed `xAI text-to-speech failed (400).`, and no WAV was written. The empty lines also counted toward the character cost.

### A blank line is silence

`segment_text_is_blank` is true when `strip()` leaves nothing. That covers an empty string and a line that is only spaces. `estimate_speech_cost` skips those segments, so they are not in the character count. A line that still has a word keeps every character, including a space next to the word. `SpeakTranscript` does not call `synthesize` for a blank segment. The timeline still has that segment. Its clip is a `silent_clip`: same sample rate and channels as the spoken audio, and zero frames. The slot from `start` to `end` stays zero, so a later line is still placed at its own `start`. If every segment is blank, including a transcript with no lines, `SpeakTranscript` raises `SpeechFailed` with `Every line is blank, so there is nothing to speak.` before the cost question. `run_speak` prints that line and exits 1. Nothing is sent to xAI.

### Check the voice before the cost question

`RequireKnownVoice` takes a catalog and a voice id. `call()` asks the catalog for the list. It compares ids with `casefold()`, because xAI treats `liora` and `Liora` as one voice. The id you typed is still what is sent and what the cost line shows. If the id is not in the list, it raises `SpeechFailed` with `Unknown voice: <id>. Run video-voice-replacer voices to see the choices.` This runs only when `--mock-voice` is off. `run_speak` builds that command and passes it into `SpeakTranscript` as `require_known_voice`. `SpeakTranscript` does not import the catalog and does not open a socket. It calls `require_known_voice.call()` after the blank-line check and before the confirmer. The transcript is read once, inside `SpeakTranscript.call()`. `run_speak` does not read it. `TranscriptUnreadable` is still caught around that `call()`, the same way it was before the blank-line check existed. The catalog is passed into `main` the same way the speech factory is, so tests pass a `FixedVoiceCatalog` and never open a socket. When no catalog is passed, `run_speak` builds an `XaiVoiceCatalog` after the key check. If `list_voices` raises `SpeechFailed`, `RequireKnownVoice` returns without raising. The cost question still happens. A failure to load the list must not stop a voice that xAI would have accepted. An all-blank transcript raises before `require_known_voice.call()`, so listing voices is not attempted.

### Say what xAI said

Unknown voice ids are caught by `RequireKnownVoice` before any speech request. `XaiSpeechClient` does not guess that a 400 or a 404 is an unknown voice from words in the body. A word like `invalid` next to `voice` can be a different problem. The client reports the status and, when the body has one, xAI's short reason: `xAI text-to-speech failed (400): <reason>`. An empty or unreadable body stays `xAI text-to-speech failed (400).` A 401 or 403 is still `xAI rejected the API key.`

`read_error_reason` in `xai_error_reason.py` is the only function that reads that body. It looks for a JSON `error` string, or `error.message` when `error` is an object, then a JSON `message` string, then the plain text. Whitespace is collapsed to one line and the line is cut at 200 characters. `XaiVoiceCatalog` uses the same function, so a failed voice list reads `Could not list xAI voices (500): <reason>` with the same reason rules. A rejected key on that request is still `xAI rejected the API key.`

### Do not warn about a tenth of a second

The argument parser lives in `cli_parser.py` as `build_parser`. `cli.py` keeps `main`, `console_main`, and the dispatch table. Speak tests are split by behavior: blank lines, the cost question, shift warnings, and the voice check each have their own file. Fakes shared by those files live in `tests/speak_fakes.py`. xAI speech HTTP error reports live in `tests/test_xai_speech_errors.py`.

The shift warning prints the overrun to one decimal place, such as `0.8s`. A shift under about 0.05 seconds rounds to `0.0s`. That line is noise: the audio did move, but the warning says it did not. `shift_is_visible` is false when `f"{seconds:.1f}"` is `0.0`. `run_speak` prints a warning only when that is true. A 1.2 second overrun still prints. The timeline still places the later line after the clip that ran long. Only the message is skipped.

## 2026-12-06 — Hear both voices to check sync

Jason found the new voice was out of sync with the picture. He wants to hear the new voice and the original voice at the same time, so a drift is obvious.

`replace-audio` takes an optional `--with-original voice.wav`. That file is the voice track `separate-voice` wrote. The same FFmpeg command that writes the video mixes it in. FFmpeg's `amix` filter adds the sounds together. The original goes through `volume` first. The level is `ORIGINAL_VOICE_VOLUME` in `build_original_voice_mix.py`, set to `0.5`, which is half as loud as the new voice. One named constant means the new voice is not turned down, and the two stay easy to tell apart. The command then prints `Original voice mixed in for checking sync.`

Without the flag, the FFmpeg arguments are the ones from before. No original input, no `volume` filter, and no extra `amix`. A command that only passes `--background` still mixes two inputs, stops when the background ends, and does not scale either input.

With a background, the original is converted to that background's sample rate and channel layout, then mixed as a third input. Every mix uses `duration=first` (`MIX_DURATION`). The input that already set the length is the first input to `amix`: the background when there is one, and the new voice when there is not. The original voice is mixed in, and it does not make the soundtrack longer than that same command without `--with-original`. A longer original is cut off there. With a background, that point is the end of the background, so you still hear the original under the picture after a short new voice ends. Without a background, you hear the overlap with the new voice only.

The mixed FFmpeg commands are built from three parts: the `-i` inputs, the filter graph, and one output tail (`mixed_output_tail` in `mixed_output.py`). The picture is still copied and the mix is still AAC. The voice-only command, with no mix, still maps the new voice straight through.

A missing file says `This original voice file does not exist`. A file that cannot be opened says `Could not read this original voice file`. `RequireOriginalVoice` raises those before FFmpeg is started, and the CLI prints the one line and exits 1. `RequireDistinctOutput` is the one check that the output path is not the input video, the new voice, the background, or the original voice. The same path, a symlink, and a hard link all count. FFmpeg would overwrite a file it is about to read. `EVENT_VIDEO_AUDIO_REPLACED` includes `original_path` only when the flag was used. The CLI subscribes to that event and prints the sync line. The command itself does not print.

## 2026-12-06 — Fit each spoken line to its slot

Jason ran the full pipeline and the new voice drifted. xAI's take of a line is often longer or shorter than the stretch in the transcript (`end` minus `start`). `speak` used to drop each clip in at the segment start. A long clip pushed every later line forward. The words were all there, but they no longer matched the picture.

### Change the speed, keep the pitch

`FitClipToLength` takes one `WavClip` and a target length in seconds. `call()` returns a new `WavClip`. It asks FFmpeg for the `atempo` filter, through `run_command` in `ffmpeg_runner.py`. `atempo` changes how fast the line plays and does not change the pitch. Speeding a line up with a sample-rate change would make it sound higher, like a chipmunk, so this step does not do that.

`SpeakTranscript` does not build that command itself. The CLI passes `FitClipToLength` in as `fit_clip`. A test can pass a different object with the same `call()`. `--no-fit-timing` passes nothing, and the clips are placed the way they were before this step. Fitting is on when the flag is absent, including `--mock-voice`, so the timing can be tried with no API key and no charge.

A blank line is still not sent to the voice, and its clip is still silence. It is not fit.

### The speed stays in a small range

`clip_tempo.py` is the math, with no FFmpeg. `speed_factor` is the clip length divided by the slot length. Bigger than 1 means the line is too long and has to go faster. Smaller than 1 means it is too short and has to slow down.

`SLOWEST_SPEED` is `0.8`. At 0.8× the line lasts 25% longer (`1 / 0.8 = 1.25`). Slower than that, the gaps inside the sentence get long and the speaker sounds like they are hesitating. `FASTEST_SPEED` is `1.35`. At 1.35× the line lasts about 26% less time (`1 / 1.35` is about `0.74`). Faster than that, the consonants run together and the line is hard to catch on a first listen, even though the pitch did not rise. The usual problem is a line that ran long, so the fast side is a little wider than the exact mirror of 0.8×, which would be 1.25× (20% shorter). The slow side stays tighter because stretching a short line sounds worse than a modest speed-up.

Those two numbers are inside the range one `atempo` filter accepts, which is 0.5 to 2.0. The filter range is what FFmpeg can do, not what still sounds like speech. Half speed and double speed are the wrong voice for a video. `ATEMPO_MIN` and `ATEMPO_MAX` name that filter range. `atempo_chain` splits a factor that falls outside it into several filters. Each filter stays between 0.5 and 2.0, and the filters multiply back to the same factor. With today's clamp, one filter is enough. The chain is what the FFmpeg command uses, so a later change to the clamp cannot hand FFmpeg an illegal filter.

When the clamp is what actually gets applied, the clip may still be longer than the slot. `build_wav_timeline` then shifts the later lines, the same as before. No words are cut off to force a fit.

### Skip a line that is already close

`LENGTH_TOLERANCE` is `0.05`. If the clip length is within 5% of the slot, `FitClipToLength` returns that same clip and does not call FFmpeg. A two-second line that is a tenth of a second off is already close enough that a stretch would change the sound for a gap a viewer will not notice.

### One summary line

After the WAV is written, `SpeakTranscript` publishes `EVENT_LINES_FITTED` with `fitted_count` and `limit_count`. The CLI prints `Fitted 12 lines to the original timing (3 hit the speed limit).` One fitted line says `1 line`. Zero and every other count say `lines`. The command does not print. `fitted_count` is how many lines had their speed changed. `limit_count` is how many of those stopped at 0.8× or 1.35×. A line inside the 5% band counts as neither. The event is not published when `--no-fit-timing` is set, and it is not published when the cost question is cancelled.

## 2026-12-06 — Use a custom voice from the xAI account

`speak --voice` accepts a custom voice from the xAI account, by id or name. Built-in voices still come from `GET https://api.x.ai/v1/tts/voices`. Custom voices are not in that list. They are returned only by `GET https://api.x.ai/v1/custom-voices`, documented on the [custom voices](https://docs.grok.com/developers/model-capabilities/audio/custom-voices) page. The body is `{"voices": [{"voice_id", "name", ...}], "pagination_token"}`. `pagination_token` is null when there is no next page. A custom `voice_id` is sent to `POST /v1/tts` the same way as a built-in id.

### No create command

`POST /v1/custom-voices` needs an Enterprise plan. This program does not create a voice. A custom voice already on the xAI account can still be listed, and `speak --voice` can still use it by name or id.

### The catalog reads both lists

`XaiVoiceCatalog.list_voices` still reads only the built-in list. `sample-voices` uses that method, so it still speaks the built-in voices and does not spend money on a custom voice. `list_custom_voices` reads the custom list. It follows `pagination_token` until the token is missing, null, or empty, and it stops if a token comes back again. The usual team has at most 30 voices and the default page holds 100, so one response is the normal case. A voice on a later page is still accepted. The request uses the same Bearer key and the same `SpeechFailed` messages as the built-in list. Tests pass a fake `urlopen`. They do not call xAI.

### A custom voice is resolved before speech

`ResolveVoice` replaced `RequireKnownVoice`. `call()` returns the voice id to send. `run_speak` runs that command before it builds the speech client, and only when `--mock-voice` is off. `BuildSpeechClient` is constructed with the returned id, so `XaiSpeechClient` is created with the voice it will send. Nothing writes `voice_id` onto a client that already exists. `voice_label` lives in its own module. `SpeakTranscript` receives that string as `voice_label` and passes the same keyword to the confirmer (`confirm_speech_cost`, `accept_speech_cost`, or `accept_free_speech`). The cost line prints that label. It does not resolve voices and it does not know the catalog.

Resolution runs before the transcript is read. An all-blank transcript with an unknown voice, or with two custom voices of the same name, prints that voice error and never reaches `Every line is blank, so there is nothing to speak.` A known voice on an all-blank transcript still prints the blank-line error, still skips the cost question, and still writes no WAV.

An id is checked first, built-in list then custom list, with `casefold()`. A match returns the letters you typed, so `Eve` is still sent as `Eve` and the cost line stays `Voice: Eve`. Ids win over names: a custom voice named `eve` does not steal `--voice eve` from the built-in id.

If the text is not an id, custom voice names are compared with `casefold()` after `strip()`. One match returns that voice's id. The cost line is `Voice: <typed name> (<id>)`, for example `Voice: Jason Narrator (nlbqfwie)`. Two or more matches raise `SpeechFailed` with `More than one custom voice is named <name>: <id>, <id>. Use the id instead.` The ids stay in catalog order. Speak prints that line, exits 1, and writes no WAV. A built-in voice's display name is not a match unless it is also an id. No match is still `Unknown voice: <id>. Run video-voice-replacer voices to see the choices.`

If either list raises `SpeechFailed`, `call()` returns the typed value and speak still asks the cost question. A failed list must not stop a voice xAI would have accepted.

### The voices command shows them apart

`ListVoices.call` returns one `VoiceListing`: the built-in `voices`, the `custom_voices`, and `custom_list_note`. The note is `None` when the custom list loaded. `EVENT_VOICES_LISTED` carries the built-in ids, then the custom ids. The CLI prints from that result. The built-in lines are unchanged. When there is at least one custom voice, it prints a blank line, the heading `Custom voices`, then one line per voice: the voice id, two spaces, and the name. An empty custom list prints nothing else. If the custom request fails, the built-in lines still print, then `Custom voices could not be loaded.`, and the command exits 0. The built-in failure messages are unchanged: a rejected key or a network error on the built-in list still exits 1 and prints no voices.

## 2026-12-06 — Cloning how-to removed

The README used to explain how to clone a voice from a clip: separate the speech, trim a sample, and upload that file in the xAI console. That does not work for someone else's recording. xAI voice cloning requires the speaker to read a live passphrase in the console ([Voice cloning](https://x.ai/voice/cloning)), so only your own voice can be cloned. Jason decided not to use cloning, and that how-to is gone.

`voices` still lists custom voices from the xAI account, and `speak --voice` still accepts a custom voice's name or id. Those stay because they are harmless: they do not create a voice.

## 2026-12-06 — Match the new voice's loudness

A generated voice can sit several dB above or below the person in the original video. That jump is easy to hear, and it is louder still when `--background` or `--with-original` keeps the rest of the soundtrack at its old level.

### One gain, measured in LUFS

Integrated loudness (LUFS) is the average level a person hears. Two files can share a peak and still sound very different. `MeasureIntegratedLoudness` asks ffmpeg for `loudnorm=print_format=json` and reads `input_i`. That field is one number, so the code does not scrape a paragraph of filter text. The difference between the reference and the new voice, in dB, is the gain. ffmpeg's `volume=XdB` shifts LUFS by about that many dB. One LU is one dB, so a matched voice lands within about 1 LU.

The gain is applied to a temporary copy of the new voice, then the existing mix uses that file. The background and the half-volume original stay on the filters they already had. Putting `volume` into each of those three graphs would be a second copy of the same idea, and a mistake there would turn the background up too.

### The reference is a separate file

`--with-original` mixes the original voice into the output so you can hear sync. A finished export leaves that flag off. When the flag was also the loudness reference, the finished export measured the whole video, music included, and the new voice came out too loud.

`--loudness-reference` is only a measurement. It is not mixed in. Pass the clean voice from `separate-voice`, usually `voice.wav`. The order is that file when it is set, then the `--with-original` file, then the video's own audio. The background file is still not a reference. It is everything except the voice.

A `--loudness-reference` path that is not on disk is an input error, the same as a missing video or voice. `RequireReplaceInputs` checks the output path, the video, the new voice, the background, the original voice, and that reference before any ffmpeg work. The command exits 1 and prints `This loudness reference file does not exist: ...`.

### The gain stays inside 12 dB, and peaks stay inside full scale

`MAX_VOICE_GAIN_DB` is 12. A generated voice is often a few dB off, and sometimes about 10. More than 12 dB usually means the measurement is not the speaker: a noise floor, or a file that is almost silence. The command applies the 12 dB and leaves the rest of the gap, instead of blasting or muting the voice. The same number is the limit in both directions.

A positive gain can push peaks over 0 dBFS. The samples would then be chopped flat. When the gain is above zero, the filter is `volume`, then `alimiter=limit=0.95:level=false`. The limiter only caps, at just under full scale. `level=false` keeps it from turning the whole voice up. The gained file is 32-bit float, so a peak over full scale would still be stored if the limiter were missing. A negative gain does not add the limiter. `--no-match-loudness` uses `UnchangedVoiceLoudness` instead of `MatchVoiceLoudness`. That stand-in keeps the new voice path, and its cleanup and publish do nothing, so `ReplaceVideoAudio.call` always writes `matched_path`, then cleans up and publishes.

### Skip when there is nothing to trust

Silence, a measurement ffmpeg cannot finish, and digital silence (`-inf`, or anything at or below -70 LUFS, the silence gate) do not produce a gain. A clip shorter than about 0.4 seconds also has no integrated loudness, because the meter needs that much audio. The new voice is mixed as it was, and the command prints `Could not measure loudness, so the new voice level is unchanged.` A missing `ffmpeg` is still the usual install error. It is not reported as a skipped match.

`--no-match-loudness` turns the step off, the same way `--no-fit-timing` turns fitting off. The adjustment runs unless that flag is set.

`ReplaceVideoAudio` publishes `EVENT_LOUDNESS_MATCHED` with `gain_db` after the video is written. The CLI prints `Matched voice loudness (+3.2 dB).` A skipped measurement publishes `EVENT_LOUDNESS_MATCH_SKIPPED`, and the CLI prints the one note. The command class does not print.

## 2026-12-07 — A version for each pull request

Feature work lands on `develop`. `main` is for a release. The version in `pyproject.toml` now follows that. Each pull request into `develop` is `0.<pull request number>.0`. Pull request 22 is version `0.22.0`. The major stays 0 until there is a reason to call a release 1.0, and the patch stays 0. The pull request author sets that version in `pyproject.toml`.

A GitHub Actions check runs only for a pull request whose base branch is `develop`. It fails while `pyproject.toml` says anything else. The message is the version to write, for example `Set version in pyproject.toml to 0.22.0`.

### Three steps

1. The pull request sets the version, and the check above keeps it honest.
2. Merging into `develop` with a merge commit publishes a pre-release. GitHub's merge commit subject is `Merge pull request #22 from owner/branch`. The workflow reads 22 from that subject, tags the commit `v0.22.0`, and creates a GitHub pre-release. A pre-release is a real release people can open and download. The create command passes `--latest=false`, so GitHub does not mark it latest and it is not offered as the current version. A newer pre-release number would otherwise win that spot from the full release. The notes are the pull request body's "What this does and why" section: the text under that heading, stopping at the next heading. A line with the pull request link follows. If that heading is missing, or there is no text under it, the notes are the pull request title and the same link. If the tag already exists, the job stops. A commit that is not that merge subject, including a squash merge, does nothing.
3. Merging `develop` into `main` reads version `V` from `pyproject.toml` and makes `vV` the latest full release. A full release is the release GitHub marks latest. If `vV` is still the pre-release from step 2, the job runs `gh release edit vV --prerelease=false --latest` and sets the notes. If that pre-release was never created, the job creates `vV` on the `main` commit. The notes are a heading, `Changes since v<previous>`, then one line per pre-release published after that previous full release. Each line has the version, the pull request title, and a link. When nothing has been a full release yet, the heading is `Changes since the start`. Those lines are a stand-in. On release day they get replaced with a short summary written by hand. If `vV` is already a full release, the job does nothing and leaves that summary alone.

A tag created with the workflow's `GITHUB_TOKEN` does not start another workflow. Step 2 therefore both tags and publishes. Step 3 promotes or creates. Nothing waits for a tag push. The old `.github/workflows/release.yml`, which published on a tag push, is removed so a release is not created twice.

The parsing lives in `src/release_tools/`. That package is not installed with the `video-voice-replacer` command. The workflows add `src` to `PYTHONPATH` and call the modules. `ReadMergePullRequest` reads the number from a merge subject. `ReadProjectVersion` reads `pyproject.toml`. `CheckPullRequestVersion` compares that text with `0.<number>.0`. `ReadReleaseSection` takes the "What this does and why" text. `BuildPreReleaseNotes` and `BuildFullReleaseNotes` write the note text. `SelectReleasesSince` picks the pre-releases after the previous full release, oldest first. `DecideReleaseAction` chooses create, edit, or skip, including when no release exists yet. The workflow runs the word that command prints.

## 2026-12-29 — A map of the design patterns

The code already uses a small set of patterns: command objects with `call()`, queries, probes, value objects, protocols, factories, a null object, event listeners, adapters, builders, and the package entry point. `docs/design-patterns.md` names each pattern that is in the tree, says what it is for here, and points at real files. A pattern the code does not use is left out, including a repository and a presenter. The list stays short so a reader can open each path and check it.

The minor version moves from `0.22.0` to `0.23.0`. The version lives in `pyproject.toml`. The package `__init__.py` is empty and has no `__version__`, so that file stays as it is.
