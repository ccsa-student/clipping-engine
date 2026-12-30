# Clipping Engine

Drag video clips in, get vertical videos for TikTok, Instagram Reels and YouTube Shorts out. It finds the best moments, cuts the dead air, fits the picture to a phone and writes captions in each app's own default style. The videos are made on your computer: no account needed, nothing uploaded, nothing posted for you.

![A wide original above, the vertical result below, in six layouts](_shared/layouts.svg)

## Start (Windows)

1. Install Python 3.12, 3.13 or 3.14: `winget install Python.Python.3.14`. Not a newer one, the speech model has no version for it yet. Then ffmpeg: `winget install Gyan.FFmpeg`
2. Get this folder: **Code**, then **Download ZIP**, and unpack it. Or `git clone` it.
3. Drag your clips, or a folder of them, onto `make-clips.cmd`.

The first time, it installs what it needs, speech model included: about 3 GB with an NVIDIA card, 1 GB without. Then it asks one thing: **one reel** of the best moments, or **a separate clip** of each. When it is done, a review page opens in your browser.

If a file name has `&` or `%` in it, drop its folder instead.

On a Mac or Linux: `python3.14 setup/install.py` once, then `python3 _tools/clip.py my-clips --open`. Every change is tried on Windows, Linux and a Mac with a short spoken clip. On a Mac nobody has used it for real clips yet.

## Studio

`studio.cmd` opens the engine in your browser, with the rest of a creator's week around it. Drop recordings on **Clip** and it makes videos of the best moments. Then change what you like:

- **Everything said** shows every sentence of the recording. Click the ones you want and make them a clip, or strike out a dull one.
- The video on the left shows titles, captions and crop as you change them, with each app's own buttons over it. Nothing has to be made for that.
- Under **What is shown**, drag the frame over the original.
- **Let an agent choose** gives you the text to paste into an AI agent. It reads everything before it chooses, which the program cannot.

Press **Make it again** when it looks right.

Only **Clip** does real work behind the screen. The other three are front ends: they start with examples that go once you add your own, what you do there is kept in `records.json` in the `.clipping-engine` folder of your user folder, and nothing is sent anywhere. Copy that file to back it up.

- **Plan** holds every video as one record, from Idea to Published, with its script, shot list and teleprompter. Look at them as a list, a calendar or a board.
- **Publish** holds every post the same way, each linked to its video. **Make drafts** on a finished clip adds one for each app, with the text to copy and the video to download. A few days after a clip went out, type in its views: **Results** then shows which kind of clip does better.
- **Payment** keeps the companies you work with, the people there, each deal's stage and next step, and what is late.

[_meta/studio.md](_meta/studio.md) says what is connected and why the three are set up this way.

**Clean up** on **Clip** shows what takes up space on your disk. There you delete a video together with its working files and the copies of its recordings, or only the working files. Your own recordings are never touched.

### Your own font and caption colour

On **Clip**, open **Captions**. Add any `.ttf` or `.otf` file, pick a background on the colour wheel, and see it on the video at once. The letters turn black or white, whichever reads better. **Keep this look for new videos** uses it from then on.

## What you get

For every video, in `runs/`:

- a version for each app, 1080x1920, at the loudness the apps play at
- a version without words, and the subtitles as a file, for captions made inside an app
- a cover for each app that survives the crop of the profile page
- post text for each app, within its limits
- a review page that draws each app's buttons over the video
- a cut list for Premiere, one for Resolve and one for older versions, to go on editing there

## Change what it chose

Every choice is in a text file. Change it, drop the run's folder on `make-clips.cmd` again, and only what depends on it is made again. Putting clips in another order takes seconds.

| To change | Open in the run's folder |
|---|---|
| which moments, their order, the words on screen | `02_pick/picks.yaml` |
| the crop | `03_frame/frames.yaml`, next to `storyboard.jpg` |
| post text and covers | `05_post/posts.yaml` |

| To change for every run | Open |
|---|---|
| your handle, logo, closing line, words to bleep, names to spell right | [_shared/brand.md](_shared/brand.md) |
| what counts as a good moment, how long videos are | [_shared/picking.md](_shared/picking.md) |
| layouts | [_shared/framing.md](_shared/framing.md) |
| typeface, size, colour, safe area | [_shared/platforms/](_shared/platforms/tiktok.md) |

## Paid clipping campaigns

Copy [_templates/brief.md](_templates/brief.md) next to your clips and fill it in from the campaign page: length, platforms, hashtags, tags, watermark, disclosure, what not to say. The videos and post text are made to match, and a check list says what does not.

## With an AI agent

The program hears loudness and wording. It does not understand a joke, and in talk it often picks a question without its answer. An agent does better, and there are two ways to use one.

**From any chat, through MCP.** On **Clip**, press **Connect an AI agent** and copy the command for Claude, ChatGPT, Gemini or another agent. It can then make videos, change the moments, restyle captions and see how earlier clips did. It cannot post or delete. ChatGPT in the browser needs OpenAI's tunnel on a Business, Enterprise or Edu plan.

**Inside this folder.** Open this folder in Claude Code, or any agent that reads `AGENTS.md`, and say "make a reel from these clips". It reads everything that was said, chooses the moments itself, keeps a list of what it left out and why, writes titles, and stops after each step so you can look.

## No NVIDIA card?

It works without one, only slower: a clip of four minutes took four and a half on a six-core processor. If [OpenWhispr](https://openwhispr.com) is installed with a Whisper model, that hears the words. If not, a small model runs on your processor.

## Good to know

Use only clips you are allowed to use.

If you pressed a key at the good parts while recording, or viewers made clips on Twitch, tell it: [what people already showed you](_shared/picking.md#what-people-already-showed-you).

If a recording has several sound tracks, the first is used. Languages written without spaces, such as Japanese, Chinese and Thai, do not get usable captions yet.

The program is under the [MIT licence](LICENSE): use it, change it and pass it on, as long as that file stays with it. The typefaces and the face detector belong to others. They are bundled under the SIL Open Font License and MIT, with their licences next to them. The real Instagram typeface is not open, so a close stand-in is used.

To work on the program itself: [_meta/plan.md](_meta/plan.md) is what it should do, [_meta/passes.md](_meta/passes.md) what was fixed and what is still rough. For the tests, install `pytest` and `playwright` into `~/.clipping-engine/venv` and run `python -m pytest` with it. Some of them open the studio in Chrome, Edge or Chromium. GitHub runs them on Linux, Windows and a Mac after every push.
