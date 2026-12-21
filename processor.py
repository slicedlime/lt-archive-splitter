import os.path
import sys

import ffmpeg

from segment import Segment


def split_arguments(arguments: str) -> list[Segment]:
    """Split an argument into a list of segments"""
    return [Segment(x) for x in arguments.split(",")]


def process(segments: list[Segment], output_file: str) -> int:
    streams = []
    for s in segments:
        v, a = _streams_for_segment(s)
        streams.append(v)
        streams.append(a)
    ffmpeg.concat(*streams, v=1, a=1).output(output_file).overwrite_output().run()


def _streams_for_segment(segment: Segment) -> tuple[ffmpeg.nodes.Node, ffmpeg.nodes.Node]:
    metadata = ffmpeg.probe(segment.filename)
    if not metadata:
        raise ValueError(f"Unable to get metadata for input {segment.filename}")

    video_streams = [x for x in metadata['streams'] if x['codec_type'] == 'video']
    if not video_streams:
        raise ValueError(f"Unable to determine duration for input {segment.filename}")

    video = video_streams[0]
    if segment.end == -1:
        segment.end = int(video['nb_frames'])

    # Stupid format is stupid
    frame_rate_parts = video['avg_frame_rate'].split("/")
    frame_duration = float(frame_rate_parts[1]) / float(frame_rate_parts[0])

    start = max(segment.start, 0) * frame_duration
    end = segment.end * frame_duration

    clip = ffmpeg.input(segment.filename)
    if segment.start > 0 or segment.end > 0:
        return clip.video.trim(start=start, end=end), \
            clip.audio.filter('atrim', start=start, end=end).filter('asetpts', 'PTS-STARTPTS')
    return clip.video, clip.audio


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise EnvironmentError("Need two arguments: a render specification and an output file name")

    process(split_arguments(sys.argv[1]), sys.argv[2])
