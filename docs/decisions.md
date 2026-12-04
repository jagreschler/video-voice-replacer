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

The command receives the bus in its constructor (composition). There is no mixin.

### Boolean checks in tests

PEP 8 says not to write `value == False`. Tests use `not path.exists()` instead.

### Test helpers

`tests/media_probe.py` asks ffprobe how long a file is and whether it has an audio stream. `tests/__init__.py` is empty on purpose: it makes `tests` a package so the tests can import that helper. pytest is configured with `pythonpath = ["."]` so that import works. The program itself is still imported from the installed package.

### One command class per step

`ExtractAudio` takes `video_path` and `output_path` as keyword arguments and does the work in `call()`. The CLI only parses arguments and calls that method. Tests call the same method, so they do not depend on the wording of the source code.
