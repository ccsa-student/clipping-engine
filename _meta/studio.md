# Studio - what is connected

| Area | Behind the screen |
|---|---|
| Clip | the real engine: starts runs, shows how far they are, plays results, shows changes to moments, crops, titles and captions before they are made, and makes them again |
| Plan | front end. Videos, each with a script, a shot list and a teleprompter |
| Publish | front end. Posts. Drafts made from a finished clip use its real video, cover and post text, and all three can be taken from there. Nothing is posted |
| Payment | front end. Companies, people, deals and money in |

The three front ends keep everything in the browser and start from the examples in `studio/sample.js`. The examples of a list are shown until it holds something of your own, and one you changed counts as your own. `studio/records.js` holds the rules, `studio/views.js` the list, board, calendar and record parts they share.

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

## When two things change at once

| If | Then |
|---|---|
| you change a moment on Clip and leave before making it again | the change is kept in this browser, per video, until you make it or press "Undo my changes" |
| an agent or another window changes a video | Clip notices within about four seconds. If you had changes of your own you choose which ones stay, and nothing is written over |
| two windows are open on Plan, Publish or Payment | each shows what the other did. If both changed the same field, the one saved last stays |
| clips change places | a draft on Publish belongs to its moment, not to "clip 1", so it keeps its video. If the moment was taken out, it says so |
| a job stops halfway | its videos are not shown next to the old texts. "Finish it" goes on |
| a file in `runs/` cannot be read | that one video says why. The others work |

## Tests

`tests/test_studio.py` covers the server, `tests/test_agent.py` the MCP tools, and `tests/test_preview.py` what is shown before it is made, and `node --test tests/*.test.mjs` the rules for records, sentences, playing, progress and changes that are not made yet. What the pages do in a browser has no test in here.
