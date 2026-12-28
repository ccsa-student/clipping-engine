# Studio - what is connected, and what the editor has

| Area | Behind the screen |
|---|---|
| Clip it | the real engine: starts runs, shows progress, plays results, changes moments and makes them again |
| Finishing edits | front end. Real video, real preview, kept in the browser. No export |
| What to make, Making it, Use it everywhere, Paid work, Analytics | front end on sample data from `studio/sample.js` |

It listens on this computer only and refuses requests from other websites.

## The editor against CapCut's desktop app

Drawn from CapCut's own guides and independent ones, read in December 2026. The app itself was not opened.

| Area | Works here | Shown, needs AI | Not here |
|---|---|---|---|
| Timeline | main track with magnet, overlays, text and audio tracks, snapping, linkage, markers, split, trim, delete left and right, groups, box selection, lock, hide, mute, zoom, hover preview, undo | | compound clips, multicam |
| Picture | size, place, turn, opacity, crop, mirror, freeze, reverse, 12 blend modes, 6 masks, green screen, split screens, align, blurred or coloured background, cover frame, replace | background removal, follow a person, tracking, steadying, retouching, sharpening to 4K | drawn masks, moving masks |
| Speed | 0.1 to 8 times, curves with 6 presets and your own, pitch on or off | smooth slow motion | |
| Movement | keyframes with easing, 9 ways in, 8 ways out, 9 effects, 5 transitions | | free keyframe graphs, body effects |
| Colour | filters with strength, 15 sliders, curves, wheels, one colour at a time, LUT files, adjustment layers | | match to another clip, scopes |
| Sound | volume to 300%, fades, left and right, voiceover, separate from video, even loudness, lower under speech, beat markers, 6 voice effects, clearer voice, 7 sound effects | noise removal, voice from music | music library |
| Words | 6 styles, outline, shadow, glow, box, bend, spacing, typewriter, SRT in and out, edit the video by its captions, light up the word being said, cut silent gaps | captions for imported files, translation, read aloud | |
| Whole edit | 5 one-click templates, 4 shapes, export settings, shortcuts | making pictures or video | the export itself, cloud, teams |

## Tests

`tests/test_studio.py` covers the server. `node --test tests/edit-model.test.mjs` covers cutting, speed and captions in the editor.
