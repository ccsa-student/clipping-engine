# 04_render - make one version per app

One job: turn the picks and frames into finished videos.

## Inputs
- Working (this run): `../../runs/{run}/02_pick/picks.yaml`
- Working (this run): `../../runs/{run}/03_frame/frames.yaml`
- Working (only if you want another look): `../../runs/{run}/style.yaml`, with `font`, `background` and `titles`. Fonts live in the `fonts` folder of `.clipping-engine`, in your user folder
- Reference (every run): `../../_shared/platforms/tiktok.md`
- Reference (every run): `../../_shared/platforms/reels.md`
- Reference (every run): `../../_shared/platforms/shorts.md`

The program reads these. Open them yourself only when the words on screen look wrong.

Do NOT load: the transcripts, `_shared/picking.md`, `_shared/framing.md`.

## Process
1. Run `python _tools/clip.py runs/{run} --until render`. A version whose picks, frames, brand and brief have not changed is left alone, and one that only changed its number is moved.

## Outputs
In `runs/{run}/04_render/{video}/`, where `{video}` is `reel`, or `clip-1`, `clip-2` and so on:
- `tiktok.mp4`, `reels.mp4`, `shorts.mp4`: with that app's own style of words on them
- `clean.mp4`, `captions.srt`: no words, for adding them inside an app
- `premiere.otio`, `resolve.otio`: the cuts, for opening in that editor. They hold the clips' places on this computer. `cutlist.edl`: the same for versions that cannot read those. It asks for a frame rate, and the title says which

## Check
Play one version from start to end with the sound on. No word is cut off, the captions say what is said, and the first two seconds make you want the third. (The technical list is checked by script in the next stage.)
