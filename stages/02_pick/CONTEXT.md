# 02_pick - choose the moments and their order

One job: decide which seconds are used, in what order, with which words on top.

## Inputs
- Working (this run): `../../runs/{run}/02_pick/picks.yaml`, once step 1 has written it
- Working (this run, only the lines around a moment you want to move): `../../runs/{run}/01_watch/{clip}.txt`
- Working (this run, paid campaigns only): `../../runs/{run}/brief.md`
- Reference (every run): `../../_shared/picking.md`

Do NOT load: the `.json` files, `_shared/platforms/`, other runs.

## Process
1. Run `python _tools/clip.py runs/{run} --until pick`. It scores every run of whole sentences and writes the best ones, with runners-up below them.
2. Read each `says` against the list at the end of `picking.md`. The program hears loudness and wording, not meaning, so this step is where the video gets good. Move `start` and `end` to where a thought begins and lands, swap in runners-up, drop what is weak.
3. Put the strongest line first. A short video of strong moments beats a long one with filler.
4. Write a `title` where it helps: the first pick of a reel, every pick of a clips run. Six words at most, and nothing the clip does not deliver.
5. Correct misheard words in `says`. The captions are made from it.

## Outputs
- `picks.yaml` -> `runs/{run}/02_pick/`

## Check
Read only the `says` lines aloud, top to bottom. Somebody who knows nothing about the clips can follow every one, and would stay after the first.
