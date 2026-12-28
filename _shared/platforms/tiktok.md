---
name: TikTok
file: tiktok
font: fonts/tiktok/TikTokSans.ttf
axes: {Optical size: 16, Width: 100, Weight: 650, Slant: 0}
line: 1.2
caption: {size: 74, color: "#FFFFFF", outline: {color: "#000000", width: 0.06}}
title: {size: 78, color: "#000000", box: {color: "#FFFFFF", x: 0.42, top: 0.5, bottom: 0.47, radius: 0.2, hug: true}}
palette: ["#FFFFFF", "#000000", "#EB3F3F", "#FF943A", "#F2CE44", "#78C35E", "#00B29C", "#00AACE", "#3297F1", "#1F43B5"]
safe: {top: 240, right: 120, bottom: 660, left: 120, bottom_without_ads: 450}
limits: {seconds: 600, caption: 2200, hashtags: 5}
---
# TikTok - how text looks and where it may sit

| Choice | Based on |
|---|---|
| TikTok Sans, bundled under the SIL Open Font License | TikTok says it is the face behind "Classic" in the app: [announcement](https://developers.tiktok.com/blog/tiktok-sans-open-source), [files](https://github.com/tiktok/TikTokSans) |
| Captions: white, black outline, sentence case, whole phrases | screenshot of the app's own auto-captions; size and outline matched by overlaying a render on it |
| Title: black on a white label | the text tool's first two colours with its background button on; padding and corners measured from a screenshot |
| Palette | sampled from the app's colour row, in its order |
| Safe area | [ManyPixels' measurements](https://www.manypixels.co/blog/social-media-design/tiktok-ad-specs) of TikTok's in-feed ad template. TikTok publishes nothing for ordinary posts, so this is on the careful side |
| `bottom_without_ads` | captions may go this low when they would cover a face otherwise. [One guide](https://adaptlypost.com/blog/social-media-safe-zones-2027-complete-guide) puts the app's own text and buttons over the lowest 320 px of an ordinary post, more when the caption is long |
| 5 hashtags | [reported since August 2025](https://planoly.com/blog/tiktok-5-hashtag-limit); sources disagree |
