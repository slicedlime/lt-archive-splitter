import sys

import ffmpeg

from segment import Segment

INPUT_TIME_CODE_FRAME_RATE = 60

DEBUG = False


class InputFile:
    def __init__(self, segment: Segment):
        self.initial_offset = segment.start_time(INPUT_TIME_CODE_FRAME_RATE)
        init_args = {}
        # This assumes later re-uses of the same input file are later in the file
        if self.initial_offset > 0:
            init_args['ss'] = self.initial_offset
        self.stream = ffmpeg.input(segment.filename, **init_args)


input_cache: dict[str, InputFile] = {}


def split_arguments(arguments: str) -> list[Segment]:
    """Split an argument into a list of segments"""
    return [Segment(x) for x in arguments.split(",")]


def process(segments: list[Segment], output_file: str) -> int:
    stream_pairs = []
    output_fps = 0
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


def _streams_for_segment(segment: Segment) -> tuple[ffmpeg.nodes.Node, ffmpeg.nodes.Node, float]:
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

    input_stream = input_cache.get(segment.filename)
    if not input_stream:
        input_stream = InputFile(segment)
        input_cache[segment.filename] = input_stream

    clip = input_stream.stream
    if segment.trim_start() or segment.trim_end():
        args = {}
        if segment.trim_start():
            args['start'] = segment.start_time(INPUT_TIME_CODE_FRAME_RATE) - input_stream.initial_offset
        if segment.trim_end():
            args['end'] = segment.end_time(INPUT_TIME_CODE_FRAME_RATE) - input_stream.initial_offset

        return clip.video.filter('trim', **args).filter('setpts', 'PTS-STARTPTS'), \
            clip.audio.filter('atrim', **args).filter('asetpts', 'PTS-STARTPTS'), frame_rate
    return clip.video, clip.audio, frame_rate


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise EnvironmentError("Need two arguments: a render specification and an output file name")

    process(split_arguments(sys.argv[1]), sys.argv[2])
