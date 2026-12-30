# Studio - what is connected

| Area | Behind the screen |
|---|---|
| Clip | the real engine: starts runs, shows how far they are, plays results, shows changes to moments, crops, titles and captions before they are made, and makes them again |
| Plan | front end. Videos, each with a script, a shot list and a teleprompter |
| Publish | front end. Posts. Drafts made from a finished clip use its real video, cover and post text, and all three can be taken from there. Nothing is posted. Views are typed in by hand |
| Payment | front end. Companies, people, deals and money in |

The three front ends keep everything in `records.json` in the `.clipping-engine` folder and start from the examples in `studio/sample.js`. Only what you look at, such as how a list is sorted, stays in the browser. The examples of a list are shown until it holds something of your own, and one you changed counts as your own. `studio/records.js` holds the rules, `studio/views.js` the list, board, calendar and record parts they share.

## What you see before it is made

The browser plays the recording itself and draws over it. What it draws comes from the engine, so there is one set of rules and not two:

| Shown | Where it comes from |
|---|---|
| which seconds, in which order | `clip.compose`, the function that also plans the real video. `_tools/preview.py` turns its answer into seconds |
| the crop | `03_frame/frames.yaml`. A moment that is new there is framed when it is opened, which takes some seconds. A crop you drag is written there when you make the video |
| titles and captions | the pictures `render.sheet` draws for the real video, at half the size |
| the app's own buttons | `studio/faces.js`, which the review page uses too |

Not in it: the loudness, a bleep over a banned word, and the colours of an HDR recording. If the browser cannot play the recording, Clip says so and shows the last finished video.

Recordings are sent to the browser in pieces of 2 MB. A page only gets six connections, and a few players of one large file would keep them all.

`studio/editor.js` holds the parts together: `phone.js` is the player, `moments.js` the list of moments, `transcript.js` everything that was said, `crop.js` the frame over the original, `captions.js` their look. The rules without a page around them are in `said.js` (which sentences are in), `timeline.js` (what plays when) and `progress.js` (how far a job is).

It listens on this computer only and refuses requests from other websites.

An editor and an analytics area were built and taken out again in December 2026. Both are in the history at `fb771cd`.

## How the records work

Videos, posts, deals and companies are linked, so a sponsor shows on its video and a video shows on its posts.

| Rule | Taken from |
|---|---|
| Few statuses, and each names a state, not a task | [Kentico](https://docs.kentico.com/guides/digital-marketing/work-with-workflows/content-workflow-best-practices), [Capsule](https://capsulecrm.com/blog/sales-pipeline-stages/) |
| A field is asked for at the status that needs it, not on the first day. You can move on anyway | [HubSpot](https://blog.hubspot.com/marketing/crm-data-model) |
| Earlier versions are kept. A post you bring back returns as a draft | [ApostropheCMS](https://apostrophecms.com/guides/guide-to-editorial-workflows) |
| Fixed lists instead of free text, and the same name typed twice stays one company | [Pipedrive](https://www.pipedrive.com/en/blog/crm-and-data-entry) |
| Every open deal has a next step with a date, and a lost one has a reason | [Capsule](https://capsulecrm.com/blog/sales-pipeline-stages/) |
| A deal that goes quiet is marked | [Pipedrive](https://support.pipedrive.com/en/article/the-rotting-feature) |
| Money likely to come in is each fee times the chance at its status | [HubSpot](https://blog.hubspot.com/customers/6-sales-reports-to-improve-your-forecast) |

The chances and the days before something counts as quiet or stuck are guesses. Change them at the top of `studio/records.js`.

## What it learns from

Three days after a clip went out, Publish asks for its views. **Results** holds each clip against the usual of its app, which is the middle one of all your clips there. So a clip on TikTok can be put next to one on Shorts, and one big hit does not move everything.

Then it splits the clips in two, five ways: who found the moment, the program's score, the length, words on top, and whether it opens with a question. One moment counts once, however many apps it went to. Below five clips on a side it says "Too few to tell", and below a quarter more views "No real difference". These limits are guesses, at the top of `studio/results.js`. It is a hint and no proof: a clip that opens with a question may have done well for another reason.

What it knows about a clip is copied into its post when the draft is made, so it stays when the video is deleted. An agent gets the same numbers with `past_results`. The program itself does not change how it picks.

## Cleaning up

`_tools/disk.py` does the work. A recording you drop in is copied to `uploads` in the `.clipping-engine` folder, because a browser does not say where a file is.

| Deleted | With it go | Never |
|---|---|---|
| a video | its folder in `runs/`, its working files, and the copies no other video uses | recordings in your own folders |
| working files | the cut pieces and the pictures of the words | the notes that say what is finished, so nothing is made again that is still right |
| a recording no video uses | that copy. It is offered an hour after it arrived | one that is named in any `run.yaml` |

Nothing is deleted while a job runs, and an agent cannot delete. If you have the program in two folders, both share `uploads`, and one does not know what the other uses.

## When two things change at once

| If | Then |
|---|---|
| you change a moment on Clip and leave before making it again | the change is kept in this browser, per video, until you make it or press "Undo my changes" |
| an agent or another window changes a video | Clip notices within about four seconds. If you had changes of your own you choose which ones stay, and nothing is written over |
| two windows or two browsers are open on Plan, Publish or Payment | each shows what the other did, another browser as soon as you come back to it. If both changed the same field, the one saved last stays |
| the studio is stopped while you write | the browser keeps what you wrote and saves it when the studio is back, also after the page was closed |
| `records.json` cannot be read | the three areas say so and nothing is written over it. Clip works |
| a video is deleted | its drafts keep their text and say that the video is gone |
| clips change places | a draft on Publish belongs to its moment, not to "clip 1", so it keeps its video. If the moment was taken out, it says so |
| a job stops halfway | its videos are not shown next to the old texts. "Finish it" goes on |
| a file in `runs/` cannot be read | that one video says why. The others work |

## Tests

`tests/test_studio.py` covers the server, `tests/test_agent.py` the MCP tools, and `tests/test_preview.py` what is shown before it is made, and `node --test tests/*.test.mjs` the rules for records, sentences, playing, progress changes that are not made yet, saving, and results. `tests/test_pages.py` opens the studio in a real browser and clicks through it. `tests/stand_in.py` takes the place of the engine there, so that a video is done in half a second. Set `STUDIO_BROWSER` to use a certain browser.
