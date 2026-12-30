# Clipping Engine

Drag video clips in, get vertical videos for TikTok, Instagram Reels and YouTube Shorts out. It finds the best moments, cuts the dead air, fits the picture to a phone and writes captions in each app's own default style. The videos are made on your computer: no account needed, nothing uploaded, nothing posted for you.

![A wide original above, the vertical result below, in six layouts](_shared/layouts.svg)

## Start (Windows)

1. Install [Python](https://www.python.org/downloads/) 3.12 or newer, and ffmpeg: `winget install Gyan.FFmpeg`
2. Get this folder: **Code**, then **Download ZIP**, and unpack it. Or `git clone` it.
3. Drag your clips, or a folder of them, onto `make-clips.cmd`.

The first time, it installs what it needs, speech model included: about 3 GB with an NVIDIA card, 1 GB without. Then it asks one thing: **one reel** of the best moments, or **a separate clip** of each. When it is done, a review page opens in your browser.

If a file name has `&` or `%` in it, drop its folder instead.

On a Mac or Linux: `python3 setup/install.py` once, then `python3 _tools/clip.py my-clips --open`. This has not been tried out yet.

## Studio

`studio.cmd` opens the engine in your browser, with the rest of a creator's week around it. Drop recordings on **Clip**, change the moments it chose, and open any result in the editor.

**Clip** runs the engine, and **Analytics** reads your own numbers once you connect an account. The other five areas (Plan, Create, Edit, Publish, Payment) are front ends: you can use them and they remember what you do in that browser, but they run on sample data and nothing is sent anywhere. The editor works on real video, but cannot export one yet. [_meta/studio.md](_meta/studio.md) lists what it has and what it does not.

### Your own font and caption colour

On **Clip**, open **How captions look**. Add any `.ttf` or `.otf` file, pick a background on the colour wheel, and make the video again. The letters turn black or white, whichever reads better. **Keep for new videos** uses the same look from then on. The editor has the same fonts and wheel.

### Your numbers from TikTok, Instagram and YouTube

**Analytics** has a tab for each app, your best clips at the top, and a page for every clip. Press **Connect an account** and follow the steps there. You need your own free developer app with each company.

| | What it needs | What it cannot tell you |
|---|---|---|
| YouTube Shorts | a Google Cloud project. While that is marked as testing, you sign in again every 7 days | which videos are Shorts: upright ones of up to 3 minutes are counted |
| Instagram Reels | a creator or business account | where people leave, and views per day from before you connected |
| TikTok | an app in sandbox mode with your account added | watch time, where people leave, and views per day from before you connected |

It only reads. The keys and numbers stay in `~/.clipping-engine` on your computer as plain text, and **Disconnect** deletes them. This has been tested against stand-ins for the three services, not yet with real accounts.

## What you get

For every video, in `runs/`:

- a version for each app, 1080x1920, at the loudness the apps play at
- a version without words, and the subtitles as a file, for captions made inside an app
- a cover for each app that survives the crop of the profile page
- post text for each app, within its limits
- a review page that draws each app's buttons over the video
- a cut list that opens in Premiere and Resolve

## Change what it chose

Every choice is in a text file. Change it, drop the run's folder on `make-clips.cmd` again, and only what depends on it is made again.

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

The program hears loudness and wording. It does not understand a joke. An agent does, and there are two ways to use one.

**From any chat, through MCP.** On **Clip**, press **Connect an AI agent** and copy the command for Claude, ChatGPT, Gemini or another agent. It can then make videos, change the moments, restyle captions and look up your best clips. It cannot post. ChatGPT in the browser needs OpenAI's tunnel on a Business, Enterprise or Edu plan.

**Inside this folder.** Open this folder in Claude Code, or any agent that reads `AGENTS.md`, and say "make a reel from these clips". It reads the transcripts, picks with some judgement, writes titles, and stops after each step so you can look.

## No NVIDIA card?

It works without one, only slower: a clip of four minutes took four and a half on a six-core processor. If [OpenWhispr](https://openwhispr.com) is installed with a Whisper model, that hears the words. If not, a small model runs on your processor.

## Good to know

Use only clips you are allowed to use.

If a recording has several sound tracks, the first is used. Languages written without spaces, such as Japanese, Chinese and Thai, do not get usable captions yet.

Typefaces are bundled under the SIL Open Font License and the face detector under MIT, with their licences next to them. The real Instagram typeface is not open, so a close stand-in is used.

To work on the program itself: [_meta/plan.md](_meta/plan.md) is what it should do, [_meta/passes.md](_meta/passes.md) what was fixed and what is still rough. For the tests, install `pytest` into `~/.clipping-engine/venv` and run `python -m pytest` with it.
