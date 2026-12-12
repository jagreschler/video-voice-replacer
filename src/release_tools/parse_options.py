import argparse


def parse_options(argv, *flags):
    parser = argparse.ArgumentParser()
    for flag in flags:
        parser.add_argument(flag)
    return parser.parse_args(argv)
