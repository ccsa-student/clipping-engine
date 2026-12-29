---
name: YouTube Shorts
file: shorts
font: fonts/youtube/Roboto.ttf
axes: {Weight: 900, Width: 100}
line: 1.17
caption: {size: 92, color: "#FFFFFF", shadow: {color: "#000000", alpha: 0.55, y: 0.03, blur: 0.04}}
title: {size: 103, color: "#FFFFFF", shadow: {color: "#000000", alpha: 0.55, y: 0.03, blur: 0.04}}
palette: ["#FFFFFF", "#000000", "#F60100", "#FF8C15", "#FFD825", "#36BF34", "#3EA6FF", "#9A4DFF", "#FE76DA", "#AD1455"]
safe: {top: 288, right: 192, bottom: 672, left: 48, bottom_without_ads: 450}
buttons: {right: 192, from: 960}
limits: {seconds: 180, title: 100, caption: 5000, hashtags: 15}
---
# YouTube Shorts - how text looks and where it may sit

| Choice | Based on |
|---|---|
| Roboto Black, bundled under the SIL Open Font License | the Shorts text tool's "Classic", matched by overlaying a render on a screenshot |
| White, soft shadow, no box | the same screenshot |
| Palette | sampled from the tool's colour row, in its order |
| Safe area | [Google's own template](https://services.google.com/fh/files/misc/universalsafezones-youtube.pdf) for vertical video, made for ads and used here as the careful choice |
| `bottom_without_ads` | captions may go this low when they would cover a face otherwise. [One guide](https://adaptlypost.com/blog/social-media-safe-zones-2027-complete-guide) puts the app's own text and buttons over the lowest 300 px of an ordinary post, more when the caption is long |
| `buttons` | the column of buttons beside the lower part of the video: how far in from the right it reaches, and how far down it starts. The safe area already keeps clear of it. Measured by others: 160 px ([EditBuddy](https://editbuddy.app/tools/social-media-safe-zone-overlays)), 230 px from y 1130 ([Krumzi](https://www.krumzi.com/tools/safe-zone-checker)), so a wide caption may come close |
| 3 minutes | [YouTube Help](https://support.google.com/youtube/answer/15424877?hl=en) |

YouTube's newer display faces, YouTube Sans and Marquee, are used for its interface and channel art, not for text on Shorts, and are not open.
