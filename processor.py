import sys

import ffmpeg

from segment import Segment

INPUT_TIME_CODE_FRAME_RATE = 60

DEBUG = False


class InputFile:
    def __init__(self, filename: str):
        self.filename = filename
        self.initial_offset = None
        self.segment_count = 0
        self.streams: list[tuple[ffmpeg.nodes.Stream, ffmpeg.nodes.Stream]] = []
        self.allocated_streams = 0

    def add(self, segment: Segment) -> None:
        if segment.filename != self.filename:
            raise ValueError()

        segment_start = segment.start_time(INPUT_TIME_CODE_FRAME_RATE)
        if self.initial_offset is None:
            self.initial_offset = segment_start
        else:
            self.initial_offset = min(self.initial_offset, segment_start)
        self.segment_count += 1

    def get_streams(self) -> tuple[ffmpeg.nodes.Stream, ffmpeg.nodes.Stream]:
        if not self.streams:
            self._setup()
        if self.allocated_streams >= len(self.streams):
            raise IndexError()

        stream = self.streams[self.allocated_streams]
        self.allocated_streams += 1
        return stream

    def _setup(self) -> None:
        init_args = {}
        if self.initial_offset > 0:
            init_args['ss'] = self.initial_offset
        input = ffmpeg.input(self.filename, **init_args)

        if self.segment_count == 1:
            self.streams.append((input.video, input.audio))
        else:
            vsplit = input.video.filter_multi_output('split', self.segment_count)
            asplit = input.audio.filter_multi_output('asplit', self.segment_count)
            for i in range(self.segment_count):
                self.streams.append((vsplit[i], asplit[i]))


input_cache: dict[str, InputFile] = {}


def split_arguments(arguments: str) -> list[Segment]:
    """Split an argument into a list of segments"""
    return [Segment(x) for x in arguments.split(",")]


def process(segments: list[Segment], output_file: str) -> int:
    stream_pairs = []
    output_fps = 0
    for s in segments:
        _setup_inputs(s)

    for s in segments:
        v, a, fps = _streams_for_segment(s)
        stream_pairs.append((v, a))
        output_fps = max(output_fps, fps)

    streams = []
    for v, a in stream_pairs:
        streams.append(v.filter('fps', fps=output_fps))
        streams.append(a)

    output = ffmpeg.concat(*streams, v=1, a=1).output(output_file).overwrite_output()
    if DEBUG:
        print(output.compile())
    else:
        output.run()


def _setup_inputs(segment: Segment) -> None:
    if segment.filename not in input_cache:
        input_cache[segment.filename] = InputFile(segment.filename)
    input_cache[segment.filename].add(segment)


def _streams_for_segment(segment: Segment) -> tuple[ffmpeg.nodes.Stream, ffmpeg.nodes.Stream, float]:
    metadata = ffmpeg.probe(segment.filename)
    if not metadata:
        raise ValueError(f"Unable to get metadata for input {segment.filename}")

    video_streams = [x for x in metadata['streams'] if x['codec_type'] == 'video']
    if not video_streams:
        raise ValueError(f"Unable to determine duration for input {segment.filename}")

    video = video_streams[0]

    # Stupid format is stupid
    frame_rate_parts = video['r_frame_rate'].split("/")
    frame_rate = float(frame_rate_parts[0]) / float(frame_rate_parts[1])

    input_file = input_cache[segment.filename]
    video, audio = input_file.get_streams()
    if segment.trim_start() or segment.trim_end():
        args = {}
        if segment.trim_start():
            args['start'] = segment.start_time(INPUT_TIME_CODE_FRAME_RATE) - input_file.initial_offset
        if segment.trim_end():
            args['end'] = segment.end_time(INPUT_TIME_CODE_FRAME_RATE) - input_file.initial_offset

        return video.filter('trim', **args).filter('setpts', 'PTS-STARTPTS'), \
            audio.filter('atrim', **args).filter('asetpts', 'PTS-STARTPTS'), frame_rate
    return video, audio, frame_rate


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise EnvironmentError("Need two arguments: a render specification and an output file name")

    process(split_arguments(sys.argv[1]), sys.argv[2])
