import re
from argparse import ArgumentError

import time_util

PATTERN = re.compile(r"(.*\.\w+)(?:\[(.*?)-(.*?)])?")


def from_time_arg(arg: str | None) -> int:
    if arg == "*" or not arg:
        return -1
    else:
        return time_util.from_time_code(arg)


class Segment:
    """A video segment to include, with a filename and start and end frames."""

    def __init__(self, spec: str):
        match = PATTERN.match(spec)
        if not match:
            raise ArgumentError(f"Invalid cut specification: {spec}")

        self.filename = match.group(1)
        self.start = from_time_arg(match.group(2))
        self.end = from_time_arg(match.group(3))
