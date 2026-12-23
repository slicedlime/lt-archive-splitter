# LoveTropics Archive Splitter Utility

This is a small utility made for simplifying the task of splitting the stream archives of the [LoveTropics charity
stream](https://lovetropics.org) into separate archive videos that can be uploaded to YouTube.

It can be used to cut segments out of longer video streams, but also to concatenate several such segments together
over stream breaks or technical issues or insert other clips that explain what was going on, like "stream went down
here".

The frame size is assumed to be identical for all inputs, but the frame rate can differ between input clips.

The repository contains two tools: a [video processor](#video-processor) and a [video uploader](#video-uploader).

## Prerequisites

The system must have a reasonably up-to-date python installation as well as [ffmpeg](https://ffmpeg.org/) installed.

To install python modules, use

```
pip install -r requirements.txt
```

## Video Processor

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

### Notes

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
  reference. Either way, make sure to use an editor (like DaVinci Resolve) with a timeline set to 60 fps to get
  reference time codes for cuts.

## Video Uploader

The video uploader is meant to streamline the process of uploading the finished video files. Videos are uploaded as
Private so they can be checked or tweaked before being made public. Some metadata cannot be set via the API and have to
be set manually in the edit video section on the website. Common fields that should be set like this include the "Game"
field and the AI use and brand deal disclosures.

The script also does not automatically add the video to any playlist.

Usage:

```
python upload.py <video> <thumbnail> <metadata>
```

Arguments:
- `video`: The video file, output from the processor. Usually a `.mp4` file
- `thumbnail`: 16:9 aspect ratio image to use as a thumbnail. Usually a `.jpg` - `.png` might also work, but note that
  YouTube applies size limits on the file upload size of thumbnails, so `.jpg` is generally a safer bet. Should be at
  least 1280x720.
- `metadata`: A text file containing metadata.

### Installation

The uploader needs a YouTube-enabled Google Application. Create an application, enable the YouTube API, add yourself as
a testing user, create an Oauth client and download the resulting secrets json file as yt-client.json in the repository
folder.

### Authentication

The script will provide a link for you to authenticate using the regular browser when started the first time. Click on
the link and go through the authentication steps. For the uploader to work, you have to select all the requested
checkboxes.

If the Application is not verified by Google (such as any application in testing mode), you'll need to click past a
warning dialog about the application not being verified. This involves clicking the anonymously styled "Continue"
button rather than the "Back to safety" button.

Once authenticated, the browser should redirect back andthe upload should proceed immediately.

If this method does not work for some reason, try adding `--noauth_local_webserver`. This starts the authentication
flow in a headless mode that does not use the redirect, but will instead end with giving you a code to paste into
the uploader input.

### Metadata

Metadata files contain the title, labels, date and description for the video. A metadata file is a plaintext file,
where each line is considered a part of the video description unless it starts with any of the keywords:

- `title:` - followed by the video title
- `date:` - followed by the date the stream happened
- `tags:` - followed by a comma-separated list of labels to apply to the video
- `include:` - followed by a file name to include, parsed by exactly the same rules

An example:
```
title: Love Tropics '17: Going Live with Direwolf20
tags: Love Tropics,Love Tropics 17,Minecraft
date: 2017-11-10
From the Love Tropics '17 Charity Marathon, benefitting Direct Relief.

Love Tropics is an annual 48-hour Minecraft charity livestream focused on helping people living in the Earth's tropics. To learn more about us, visit https://lovetropics.org

- https://twitch.tv/LoveTropics
- https://twitter.com/WeLoveTropics
- https://instagram.com/We_Love_Tropics
```
