# Setup questionnaire - done once

**Install.** Needs Python 3.12, 3.13 or 3.14, and ffmpeg. The speech model has no version for a newer Python yet. Run `python setup/install.py`, or drag a clip onto `make-clips.cmd`, which does it the first time. Everything goes to `.clipping-engine` in the person's home folder: packages, the speech model (1.6 GB with an NVIDIA card, 0.5 GB without), and half-finished video pieces, which may be deleted at any time.

**No NVIDIA card?** If [OpenWhispr](https://openwhispr.com) is installed and has downloaded a Whisper model, that is used to hear the words. Otherwise a small model runs on the processor. Both take about half as long as the clip lasts.

**Ask these once** and write the answers into the settings at the top of `_shared/brand.md`. No run should ask them again.

1. What is your account called? (`handle`)
2. Should your name or logo sit in a corner of every video, and in which? (`mark`, `mark_at`)
3. What should the last seconds say, if anything? (`closing`)
4. Which words must not be heard? (`bleep`)
5. Which names, products and terms come up a lot? (`names`, so they are spelled right)
6. Which hashtags go on every post? (`hashtags`)
7. Do you have a licence for Instagram's own typeface? (then see the last line of `_shared/platforms/reels.md`)
