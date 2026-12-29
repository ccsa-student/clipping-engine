# 05_post - get the videos ready to post

One job: covers, post text, and a check of everything a platform or a campaign would refuse.

## Inputs
- Working (this run): `../../runs/{run}/05_post/posts.yaml`, once step 1 has written it
- Working (this run): `../../runs/{run}/05_post/check.md`, once step 1 has written it
- Working (this run, paid campaigns only): `../../runs/{run}/brief.md`
- Reference (every run): `../../_shared/brand.md`

Do NOT load: the transcripts, `frames.yaml`, `_shared/platforms/`.

## Process
1. Run `python _tools/clip.py runs/{run}`.
2. Write `text` and `title` in `posts.yaml`. Blank means the video's opening line, which is rarely the best one. The first line is all people see before "more", so say what they get, in the person's own voice.
3. Choose the `cover`: the second to use, and the words on it. Blank means the sharpest of the first ten seconds.
4. Run step 1 again. If `check.md` starts with `fail`, the program ends with exit code 1 too. Fix what it names at the stage it belongs to.
5. Give the person `review.html`. Never post, submit to a campaign or sign in for them.

## Outputs
- `posts.yaml`, `check.md`, `review.html` -> `runs/{run}/05_post/`
- `{video}/post.md`, `{video}/{app}-cover.jpg` -> the same place

## Check
`_tools/clip.py` writes `check.md`, and its first line is `pass`. Then the person watches each version on `review.html`, with the app's buttons drawn over it, and ticks the list at the top.
