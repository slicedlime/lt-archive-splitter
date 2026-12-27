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
        self.frame_rate = 0
        self.width = 0
        self.height = 0
        self.duration = 0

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
            raise AssertionError()
        if self.allocated_streams >= len(self.streams):
            raise IndexError()

        stream = self.streams[self.allocated_streams]
        self.allocated_streams += 1
        return stream

    def setup(self) -> None:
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

        metadata = ffmpeg.probe(self.filename)
        if not metadata:
            raise ValueError(f"Unable to get metadata for input {self.filename}")

        video_streams = [x for x in metadata['streams'] if x['codec_type'] == 'video']
        if not video_streams:
            raise ValueError(f"Unable to determine duration for input {self.filename}")

        video = video_streams[0]

        # Stupid format is stupid
        frame_rate_parts = video['r_frame_rate'].split("/")
        self.frame_rate = float(frame_rate_parts[0]) / float(frame_rate_parts[1])
        self.width = video['width']
        self.height = video['height']
        self.duration = float(metadata['format']['duration']) - self.initial_offset


input_cache: dict[str, InputFile] = {}


def split_arguments(arguments: str) -> list[Segment]:
    """Split an argument into a list of segments"""
    return [Segment(x) for x in arguments.split(",")]


def process(segments: list[Segment], output_file: str) -> None:
    for s in segments:
        _setup_inputs(s)

    output_fps = 0
    output_width = 0
    output_height = 0
    for file in input_cache.values():
        file.setup()
        output_fps = max(output_fps, file.frame_rate)
        output_width = max(output_width, file.width)
        output_height = max(output_height, file.height)

    streams = []
    for i in range(len(segments)):
        s = segments[i]
        v, a = _streams_for_segment(
            s,
            output_width,
            output_height,
            output_fps,
            i == len(segments) - 1,
        )
        streams.append(v)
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


def _streams_for_segment(
    segment: Segment,
    width: int,
    height: int,
    fps: float | int,
    last: bool,
) -> tuple[ffmpeg.nodes.Stream, ffmpeg.nodes.Stream]:
    input_file = input_cache[segment.filename]
    video, audio = input_file.get_streams()
    end_time = input_file.duration
    if segment.trim_start() or segment.trim_end():
        args = {}
        if segment.trim_start():
            args['start'] = (
                segment.start_time(
                    INPUT_TIME_CODE_FRAME_RATE,
                ) - input_file.initial_offset
            )
        if segment.trim_end():
            end_time = (
                segment.end_time(INPUT_TIME_CODE_FRAME_RATE) - input_file.initial_offset
            )
            args['end'] = end_time

        video = video.filter('trim', **args).filter('setpts', 'PTS-STARTPTS')
        audio = audio.filter('atrim', **args).filter('asetpts', 'PTS-STARTPTS')

    if width != input_file.width or height != input_file.height:
        video = video.filter('scale', w=width, h=height)

    if fps != input_file.frame_rate:
        video = video.filter('fps', fps=fps)

    if last:
        video = video.filter('fade', type='out', duration='1', start_time=end_time - 1)
        audio = audio.filter('afade', type='out', duration='1', start_time=end_time - 1)

    return video, audio


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise EnvironmentError(
            "Need two arguments: a render specification and an output file name",
        )

    process(split_arguments(sys.argv[1]), sys.argv[2])
