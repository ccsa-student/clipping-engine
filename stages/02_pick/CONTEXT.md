# 02_pick - choose the moments and their order

One job: decide which seconds are used, in what order, with which words on top.

You choose, from everything that was said. The program chooses too, by loudness and word lists, for when nobody reads. Treat its choice as a hint: a quiet line that is the best of the day never makes its list.

## Inputs
- Working (this run, every line of it): `../../runs/{run}/01_watch/{clip}.txt`
- Working (this run): `../../runs/{run}/02_pick/picks.yaml`, once step 1 has written it
- Working (this run, if there is one next to the clip): `{clip}.signals.csv`, what viewers or the person already marked
- Working (this run, paid campaigns only): `../../runs/{run}/brief.md`
- Working (if you have the engine's MCP tools): `past_results`, the views earlier clips got. A hint about this person's viewers, never a reason to drop a moment that passes every question
- Reference (every run): `../../_shared/picking.md`

Do NOT load: the `.json` files, `_shared/platforms/`, other runs.

## Process
1. Run `python _tools/clip.py runs/{run} --until pick`. It writes its own choice, with runners-up, unless `picks.yaml` is there already.
2. **Rules.** Start `shortlist.md` with what this run is held to: how many moments, how long each, how long in all, from the settings at the top of `picking.md`. With a brief, its `seconds` go first, and each of its other demands becomes a question with yes or no for an answer.
3. **Nominate.** Read the transcript in stretches of about ten minutes, each beginning two minutes before the last one ended. Take the best three to five moments of a stretch, fewer if there are fewer. Write them into `shortlist.md` before you read on: first words, last words, what happens. Then add what the program chose, the lines around every `[marker]` and `[loud, nobody talking]`, and what `{clip}.signals.csv` points at.
4. **Filter.** Ask each one the questions in `picking.md`. One no and it is out, unless moving an edge turns it into a yes.
5. **Edges.** Read again from thirty seconds before to thirty seconds after what is left. Start on the first word that matters, end on the word that lands it.
6. **Compare.** Put what is left side by side, two at a time, on the points in `picking.md`. Compare a close pair again in the other order: if the winner changes, take the one that needs less explaining. If two say the same thing, keep one.
7. **Write** `picks.yaml`, best first. `start` and `end` are the first and last few words, spelled as in the transcript. They may be in the middle of a sentence. The program ends at the first place after `start` where the words of `end` are said, so write enough of them. Give the first pick of a reel, and every pick of a clips run, a `title`: six words at most, and nothing the clip does not deliver. Add `says`, the whole text, if a word was misheard or the moment starts or ends inside a sentence: the captions are made from it, so give it its capital and its full stop. If the pick had `says_for`, delete that line then. Leave `runners_up` as it is.
8. Run step 1 again. It prints every moment with its length, its title and its words, and says so where the length is unusual. One that is too long can start later, or lose a dull sentence in the middle: `without: [0:13.96-0:18.17]` takes that line of the transcript out. If either costs it its setup, take the next best.

If the transcript says that nobody speaks, keep the program's choice. It goes by the loudest and busiest parts, and `storyboard.jpg` in the next stage shows what they are.

## Outputs
- `picks.yaml` -> `runs/{run}/02_pick/`
- `shortlist.md` -> the same place: the rules, then every moment looked at, a line each, with why it is in or out

## Check
Read only what step 8 printed, from top to bottom, at the speed of speech. Somebody who knows nothing about the clips can follow every moment, and would stay after the first. No moment starts or stops in the middle of a thought.
