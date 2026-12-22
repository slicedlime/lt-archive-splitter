# LoveTropics Archive Splitter Utility

This is a small utility made for simplifying the task of splitting the stream archives of the [LoveTropics charity
stream](https://lovetropics.org) into separate archive videos that can be uploaded to YouTube.

It can be used to cut segments out of longer video streams, but also to concatenate several such segments together
over stream breaks or technical issues or insert other clips that explain what was going on, like "stream went down
here".

The frame size is assumed to be identical for all inputs, but the frame rate can differ between input clips. 

## Prerequisites

The system must have a reasonably up-to-date python installation as well as [ffmpeg](https://ffmpeg.org/) installed.

To install python modules, use

```
pip install -r requirements.txt
```

## Usage

```
python processor.py <specification> <output>
```

The specification for a render is a comma-separated list of one or more clips including the source file and time codes
for in and out cuts:

```
filename[in-out]
```

- `filename` is the path of the input file
- `in` and `out` are time specifications as:
  - A time code: `HH:mm:ss:ff`
    - The `ff` frame count is specified as relative to a 60 FPS timeline, regardless of the input framerate of the
      video clip
  - A `*` - denoting the full extent of the video in that direction - so all the way to the beginning or end
- The cut specification can be omitted - a filename with no cut specification is equivalent to `[*-*]`

An example:
```
python processor.py "LoveTropics4.mp4[13:08:52:02-*],TechIssues.mp4,LoveTropics5.mp4[*-00:31:29:17]" "Renders/12.mp4"
```

This takes the last part of file `LoveTropics4.mp4`, starting at 13 hours, 8 minutes, 52 seconds and 2/60 of a second
and running until the end of that file, then all of file `TechIssues.mp4`, then the file `LoveTropics5.mp4` starting
at the beginning and running until 31 minutes, 29 seconds and 17/60 of a second.

## Notes

This makes some assumptions and choices that are fine for LoveTropics, but may or may not be fine if you want to use
it for something else. Some quick notes:

- Frame size needs to be identical. If it isn't, you'll need to throw some resizing filter in there.
- The processor seeks to the first instance of a clip in an input file - which means clips have to be chronologically
  ordered. That is to say, you cannot place a clip from a later part of an input file before an earlier part. If you
  want to do that, remove the seeking - at the cost of a lot of processing time for large input files.
- The choice of using 60fps time codes for input rather than time fractions is somewhat arbitrary - I find it more
  useful to write `:02` than `.03333333333`. Since there tends to be a factor of 3 in video frame rates, fractions
  often become imprecise.
- Time codes not matching the input frame rate is a bit of a gotcha. Because the project is meant to be used with
  imperfect inputs (like stream recordings including frame drops), exact frame references are not a good fit. Given that
  video and audio streams are separate, we might even want to split in the middle of a frame drop with no exact frame to
  reference. Either way, make sure to use an editor (like Davinci Resolve) with a timeline set to 60 fps to get
  reference time codes for cuts.
