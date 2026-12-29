---
name: Instagram Reels
file: reels
font: fonts/instagram/BarlowCondensed-Regular.ttf
word_gap: -0.075
line: 1.29
caption: {size: 88, color: "#FFFFFF", box: {color: "#242526", x: 0.37, top: 0.35, bottom: 0.43, radius: 0.21}}
title: {size: 96, color: "#FFFFFF", box: {color: "#242526", x: 0.37, top: 0.35, bottom: 0.43, radius: 0.21}}
palette: ["#FFFFFF", "#000000", "#009BF7", "#51C33A", "#FFCA40", "#FF8500", "#FF3451", "#E50069", "#B400C1"]
safe: {top: 270, right: 65, bottom: 672, left: 65, bottom_without_ads: 450}
buttons: {right: 180, from: 1040}
limits: {seconds: 180, caption: 2200, hashtags: 5}
---
# Instagram Reels - how text looks and where it may sit

| Choice | Based on |
|---|---|
| Barlow Condensed Regular, words set closer, bundled under the SIL Open Font License | a stand-in. The app's default is a condensed Instagram Sans, which Meta does not license to others. Of the open faces compared with a screenshot this was the closest: stems 19 px against 21, word widths within 2% |
| White on a near-black rounded box | the state the text tool opens in: first typeface, background on. Seen in two captures of the same app version |
| Size, padding, corners | measured from those captures at the slider's starting position |
| Palette | sampled from the app's first colour page, in its order |
| Safe area | [Meta's ad margins as reported](https://novoads.ai/en/blog/instagram-reels-safe-zone). Nothing official exists for ordinary Reels |
| `bottom_without_ads` | captions may go this low when they would cover a face otherwise. [One guide](https://adaptlypost.com/blog/social-media-safe-zones-2027-complete-guide) puts the app's own text and buttons over the lowest 310 px of an ordinary post, more when the caption is long |
| `buttons` | the column of buttons beside the lower part of the video: how far in from the right it reaches, and how far down it starts. Captions, and titles or marks that sit that low, stay left of it. No app publishes this for ordinary posts. Measured by others: 180 px ([EditBuddy](https://editbuddy.app/tools/social-media-safe-zone-overlays)), 200 px from y 1040 ([Krumzi](https://www.krumzi.com/tools/safe-zone-checker/instagram-reels)). Phones taller than the video cut off its sides, which moves the buttons further in, so this is not exact |
| 5 hashtags | [enforced since December 2025](https://www.businesstoday.in/technology/news/story/no-more-hashtag-stuffing-instagram-limits-hashtag-usage-to-just-5-per-reel-and-post-507444-2025-12-19) |

If you hold a licence for the real typeface, put the file in `_shared/fonts/instagram/` and point `font` at it.
