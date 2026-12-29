# 01_watch - hear every word in the clips

One job: turn each clip into a transcript with times.

## Inputs
- Working (this run): the clips, wherever the person keeps them
- Working (this run, paid campaigns only): `brief.md` next to the clips, a filled-in copy of the one in `_templates/`. The program copies it into the run
- Reference (every run): `../../_shared/brand.md`, whose `names` the transcriber spells right

Do NOT load: the other stages' contracts, other runs.

## Process
1. If there are no clips, or two of them share a file name, stop and say so.
2. If it is not clear, ask one thing: one reel of the best moments, or a separate video of each?
3. Run `python _tools/clip.py {clips or folder} --shape {reel or clips} --until watch`. The first line it prints is the new run's folder.

## Outputs
- `{clip}.txt` -> `runs/{run}/01_watch/`: one sentence per line, with the times to cut it at. In between, markers made while recording, and where it is loud while nobody talks: a laugh, a cheer, a crash
- `{clip}.json` -> the same place: every word with its time, and the loudness. For the program, not for reading

## Check
Read the first ten lines of each `.txt`. The language is right and names are spelled right. If a name is wrong, add it to `names` in `brand.md`, delete that clip's two files here and run step 3 on `runs/{run}`.
