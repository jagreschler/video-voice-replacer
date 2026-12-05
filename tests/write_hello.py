def write_hello(tmp_path):
    transcript_path = tmp_path / "transcript.json"
    transcript_path.write_text(
        '[{"start": 0.0, "end": 1.0, "text": "hello"}]\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "voice.wav"
    return transcript_path, output_path
