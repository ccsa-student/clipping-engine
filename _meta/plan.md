# Plan - what V1 should be, written before any code

Every pass is compared with this list in [passes.md](passes.md). A line here changes only when a pass shows it was wrong, and the change is recorded there.

## The job

Clips in, ready-to-post vertical videos out: TikTok, Instagram Reels, YouTube Shorts. Two shapes of output:

- **reel**: the best moments of all the clips compiled into one video
- **clips**: each of the best moments as its own post, which is what clipping campaigns pay for

## What a viewer should see

1. The frame is always full. A wide source is cropped to its subject, never shrunk between blurred bars.
2. Facecam over content: the camera is lifted out, face centred, across the top third. Content fills the rest, and the original camera box is not visible a second time.
3. Slides, code or a shared screen stay whole and readable at full width. The speaker goes underneath if that leaves a panel of 800 px or more, and on top if not.
4. One speaker: eyes a little above the middle, crop locked off. It moves only when the speaker leaves it, and then it eases.
5. Two people too far apart for one crop: stacked, in the order they sit.
6. No faces: the crop sits on the action.
7. Footage that is already vertical is left alone.
8. Hard cuts on word boundaries. Dead air removed. No crossfades, whooshes, progress bars, emoji or title cards.
9. The strongest line opens the video.

## What the text should look like

10. Each platform's own default typeface, size, colour and treatment, matched against screenshots of the app.
11. Phrases appear whole, as the apps' auto-captions do. No word-by-word highlight, no capitals, no yellow.
12. Text never covers a face and never sits under the app's own buttons and caption.

## What a creator or business gets as well

13. Picks in one editable file with a score, the reasons, and the runners-up ready to swap in.
14. A version without text, for adding captions inside the app, and an SRT file.
15. A cover per platform that survives the profile-grid crop.
16. Post text per platform, held to that platform's limits.
17. A campaign brief as an input: required hashtags, tags, watermark, disclosure, length, platforms and source list, all checked before posting.
18. A brand file: handle, logo, closing line, words to bleep.
19. A page to review everything, with each app's buttons drawn over the video.
20. A cut list that opens in Premiere or Resolve.

## How it should run

21. Drag files onto `make-clips.cmd`, wait, watch. No accounts and nothing uploaded.
22. Every step leaves a file a person can open and change, and only what changed runs again.
23. Loudness lands at -14 LUFS with peaks under -1 dBTP. A script checks that and the rest of the technical list on every export.
