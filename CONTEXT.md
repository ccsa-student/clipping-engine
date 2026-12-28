# Clipping Engine - the pipeline

Listen to the clips, pick the moments, fit them to a phone, render one version per app, get them ready to post.

| Stage | Job | Leaves in `runs/{run}/` |
|---|---|---|
| `01_watch` | hear every word | a transcript per clip |
| `02_pick` | choose the moments and their order | `picks.yaml` |
| `03_frame` | fit each moment to a phone | `frames.yaml`, `storyboard.jpg` |
| `04_render` | make one version per app | the videos, subtitles, a cut list |
| `05_post` | get them ready to post | covers, `posts.yaml`, `check.md`, `review.html` |

A run has one of two shapes. **reel**: the best moments of all clips in one video. **clips**: each of the best moments as its own video, which is what paid clipping campaigns ask for.

Factory (every run): `_shared/`. Product (this run): `runs/{run}/`.

## How the program works

`python _tools/clip.py {clips, a folder, or runs/{run}} [--shape clips] [--until {stage}]`, run from the folder this file is in. Any Python will do, it finds its own packages.

It carries on from what is on disk. Transcripts, `picks.yaml`, `frames.yaml` and `posts.yaml` are kept once they exist, so an edit is never overwritten. Storyboard, videos, covers, check list and review page are made from them, and made again when they change. To have a step done from scratch, delete its file and run the same command. A clip that was exported again under the same name is listened to again by itself.

## In one go

Without `--until`, all five stages run without a stop, and `make-clips.cmd` does that for files dragged onto it. This breaks "one check per stage" on purpose. Somebody who only wants a video should get one, nothing is posted, and every choice can still be changed from the review page. An agent that was asked to do it well stops at each check.

## Where the outputs are

In `runs/{run}/{stage}/`, not in `stages/{stage}/output/`. Several jobs then sit side by side, and an old one can be opened and changed without touching the others.
