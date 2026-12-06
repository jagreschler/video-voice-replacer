MIX_DURATION = "first"


def input_arguments(paths):
    arguments = []
    for path in paths:
        arguments.append("-i")
        arguments.append(path)
    return arguments


def mixed_output_tail(output_path):
    return [
        "-map",
        "0:v:0",
        "-map",
        "[mixed]",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        output_path,
    ]


def build_mixed_command(*, input_paths, filter_graph, output_path):
    arguments = ["ffmpeg", "-y"]
    arguments.extend(input_arguments(input_paths))
    arguments.append("-filter_complex")
    arguments.append(filter_graph)
    arguments.extend(mixed_output_tail(output_path))
    return arguments
