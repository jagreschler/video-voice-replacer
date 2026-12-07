import struct


def write_float_wav(stem_tensor, wav_path, sample_rate):
    frames = _float_frames(stem_tensor)
    channel_count = frames.shape[1]
    frame_count = frames.shape[0]
    data = frames.tobytes()
    bits_per_sample = 32
    byte_rate = sample_rate * channel_count * bits_per_sample // 8
    block_align = channel_count * bits_per_sample // 8
    audio_format = 3
    fmt = struct.pack(
        "<HHIIHH",
        audio_format,
        channel_count,
        sample_rate,
        byte_rate,
        block_align,
        bits_per_sample,
    )
    fact = struct.pack("<I", frame_count)
    chunks = [(b"fmt ", fmt), (b"fact", fact), (b"data", data)]
    riff_size = 4
    for content in (fmt, fact, data):
        chunk_header = 8 + len(content)
        riff_size = riff_size + chunk_header
    with wav_path.open("wb") as wav_file:
        wav_file.write(b"RIFF")
        wav_file.write(struct.pack("<I", riff_size))
        wav_file.write(b"WAVE")
        for chunk_name, content in chunks:
            wav_file.write(chunk_name)
            wav_file.write(struct.pack("<I", len(content)))
            wav_file.write(content)


def _float_frames(stem_tensor):
    detached = stem_tensor.detach()
    transposed = detached.transpose(0, 1)
    contiguous = transposed.contiguous()
    cpu_tensor = contiguous.cpu()
    sample_array = cpu_tensor.numpy()
    frames = sample_array.astype("<f4")
    return frames
