# Studio - what is connected

| Area | Behind the screen |
|---|---|
| Clip | the real engine: starts runs, shows progress, plays results, changes moments, fonts and caption backgrounds, and makes them again |
| Plan | front end. Videos, each with a script, a shot list and a teleprompter |
| Publish | front end. Posts. Drafts made from a finished clip use its real video and post text. Nothing is posted |
| Payment | front end. Companies, people, deals and money in |

The three front ends keep everything in the browser and start from `studio/sample.js`. `studio/records.js` holds their rules, `studio/views.js` the list, board, calendar and record parts they share.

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

## Tests

`tests/test_studio.py` covers the server, `tests/test_agent.py` the MCP tools, and `node --test tests/records.test.mjs` the rules for records.
