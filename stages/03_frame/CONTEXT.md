# 03_frame - fit each moment to a phone

One job: decide what part of the wide picture is shown, and where the words go.

## Inputs
- Working (this run): `../../runs/{run}/02_pick/picks.yaml`
- Working (this run): `../../runs/{run}/03_frame/storyboard.jpg`, once step 1 has drawn it
- Reference (every run): `../../_shared/framing.md`

Do NOT load: the transcripts, `_shared/picking.md`, the clips themselves.

## Process
1. Run `python _tools/clip.py runs/{run} --until frame`.
2. Look at `storyboard.jpg`. Each tile is one shot: the finished frame, and under it the original with the crops outlined.
3. Wrong arrangement: write another name from `framing.md` into that pick's `layout` in `picks.yaml`. Right arrangement, wrong spot: change the numbers in `frames.yaml`. They stay until that pick or its clip changes.
4. Run step 1 again to see the change.

## Outputs
- `frames.yaml`, `storyboard.jpg` -> `runs/{run}/03_frame/`

## Check
Go through `storyboard.jpg` tile by tile. No face is cut, a webcam shows once and not twice, and what is being talked about is in the picture.
