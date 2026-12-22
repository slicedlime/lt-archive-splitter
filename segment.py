import re

import time_util

PATTERN = re.compile(r"(.*\.\w+)(?:\[(.*?)-(.*?)])?")


class Segment:
    """A video segment to include, with a filename and start and end frames."""

    def __init__(self, spec: str):
        match = PATTERN.match(spec)
        if not match:
            raise ValueError(f"Invalid cut specification: {spec}")

        self.filename = match.group(1)
        self.start = match.group(2) or "*"
        self.end = match.group(3) or "*"

    def trim_start(self):
        return self.start != "*"

    def trim_end(self):
        return self.end != "*"

    def start_time(self, frame_rate: float) -> float:
        return max(self._time(self.start, frame_rate), 0)

    def end_time(self, frame_rate: float) -> float:
        return self._time(self.end, frame_rate)

    def _time(self, value: str, frame_rate: float) -> float:
        if value == "*":
            return -1
        else:
            return time_util.from_time_code(value, frame_rate) / frame_rate
