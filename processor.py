import sys

import ffmpeg

from segment import Segment

INPUT_TIME_CODE_FRAME_RATE = 60

DEBUG = False

input_cache = {}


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

    clip = input_cache.get(segment.filename)
    if not clip:
        clip = ffmpeg.input(segment.filename)
        input_cache[segment.filename] = clip

    if segment.trim_start() or segment.trim_end():
        args = {}
        if segment.trim_start():
            args['start'] = segment.start_time(INPUT_TIME_CODE_FRAME_RATE)
        if segment.trim_end():
            args['end'] = segment.end_time(INPUT_TIME_CODE_FRAME_RATE)

        return clip.video.filter('trim', **args).filter('setpts', 'PTS-STARTPTS'), \
            clip.audio.filter('atrim', **args).filter('asetpts', 'PTS-STARTPTS'), frame_rate
    return clip.video, clip.audio, frame_rate


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise EnvironmentError("Need two arguments: a render specification and an output file name")

    process(split_arguments(sys.argv[1]), sys.argv[2])
