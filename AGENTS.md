# Clipping Engine

Clips go in. Vertical videos for TikTok, Instagram Reels and YouTube Shorts come out, each with a cover, post text and a page to review them on. A program does the work, you do the judging.

## Where things live

| Folder | What it holds |
|---|---|
| `stages/` | the five steps in order, one contract each |
| `runs/` | one folder per job, with what every step made. Not in git |
| `_shared/` | what stays the same every run: each app's look, framing, picking, the brand |
| `_templates/` | a blank campaign brief, and the review page |
| `_tools/` | `clip.py` runs the stages, `agent.py` offers the engine to AI agents over MCP, `accounts.py` reads numbers from the three apps, `links.py` checks the links and paths in these files |
| `studio/` | the browser app: `studio.cmd` opens it, `_tools/studio.py` serves it, [studio.md](_meta/studio.md) says what is connected |
| `setup/` | installing, and the questions that fill in the brand file |
| `_meta/` | the plan this was built against, and what each pass changed |
| `tests/` | tests for `_tools/` |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| somebody has clips | [01_watch](stages/01_watch/CONTEXT.md) | its check |
| a stage passed its check | the next number in `stages/` | its check |
| "just make it, I will look at the end" | [In one go](CONTEXT.md#in-one-go) | the review page |
| the clips are for a paid campaign | fill in a copy of [brief.md](_templates/brief.md) next to the clips, then 01_watch | its check |
| "wrong moments", "wrong order", "wrong words" | [02_pick](stages/02_pick/CONTEXT.md) | its check, then 03 to 05 again |
| "wrong crop", "I am cut off" | [03_frame](stages/03_frame/CONTEXT.md) | its check, then 04 and 05 again |
| the text looks wrong in one app | that app's file: [TikTok](_shared/platforms/tiktok.md), [Reels](_shared/platforms/reels.md), [Shorts](_shared/platforms/shorts.md) | a new render |
| "use my font", "another caption colour" | `style.yaml` in the run's folder | 04 and 05 again |
| asked for status | [runs](runs/CONTEXT.md) | report what exists |
| new person, or the program says "Run setup/install.py first" | [questionnaire](setup/questionnaire.md) | answers in `_shared/brand.md` |
| the program itself has to change | [passes](_meta/passes.md), then `tests/` | the tests pass, run with the Python in `~/.clipping-engine/venv` |

## The one rule

Nothing moves to the next stage until the last one's check passes, and nothing is posted from here. A person does that.
