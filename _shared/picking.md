---
weights: {opening: 35, energy: 20, finish: 15, reaction: 10, pace: 10, clear: 10}
signals: 40
reel: {seconds: 45, moment: [4, 11], count: 12}
clips: {seconds: 600, moment: [15, 50], count: 5}
openings:
  asks a question: [0.35]
  gives an order: [0.35, stop, look, watch, listen, imagine, wait, guess, never, remember, "don't", take, try]
  raises the stakes: [0.3, nobody, everyone, always, never, worst, best, biggest, mistake, truth, secret, wrong, lost, broke, died, scared, hate, love, crazy, insane, impossible, illegal, fired, free, problem, finally, actually, literally, honestly, weird, stupid]
  names a number: [0.2]
  talks to the viewer: [0.15, you, your, "you're"]
leaning: [and, so, but, because, or, which, that, it, "it's", he, she, they, then, also, um, uh, er, yeah, yes, no, okay, ok, right, well, like, basically, anyway]
housekeeping: [welcome, hello, good morning, good evening, subscribe, follow me, my name is, thanks for watching, thank you for watching, see you next]
---
# What makes a moment worth picking

Nobody can tell beforehand how many people will watch. What can be told is whether a moment works for somebody who saw nothing else, and which of two works better.

## Questions every moment has to pass

1. Does somebody who saw nothing else know what it is about? "He", "that" and "it" are explained inside or by the title, or can be seen.
2. Are both halves in it: the question and its answer, the claim and its reason, the setup and what comes of it?
3. Does it stop on the line that lands, and not a sentence later?
4. Can you say in one plain sentence what happens in it, or what the viewer now knows?
5. Does it mean the same alone as it did in the whole conversation?
6. Is it free of greetings, plugs and housekeeping, and does it pass every rule of the brief?

## Points to compare two of them on

1. The first line. A person, a number, a claim or a question beats a topic being announced.
2. The way from the first line to the last. Something changes: a mind, a plan, what you believed.
3. What it makes you feel: laugh, wince, want to argue.
4. Whom you would send it to, and with what message. If you cannot name anybody, the other one wins.
5. For a campaign: which one shows what the campaign is about.

## The two shapes

- **clips**: each moment is a video of its own. It needs its setup and its landing, so it is a short story and not a line.
- **reel**: one strong line or exchange per moment, and the strongest of all first, not the earliest. Neighbours should differ in subject or mood.

How long and how many is in the settings above: `moment` is the shortest and longest for one, `seconds` the most for all together. A brief's own `seconds` go first.

## What people already showed you

Better than any judgement, where it exists: the spots the person marked while recording, then the clips viewers made, then the spikes in a retention curve. A mark says where to look. What to cut there is still your choice, and it usually starts before the mark.

Markers that recording software puts into the file, such as the chapter markers of OBS, are read without being asked and stand in the transcript, for whoever reads it. Everything else goes into `talk.signals.csv` next to `talk.mp4`, before the run is started. For a moment in that list the program adds up to `signals` points. Markers from the recording get none, unless they are written into the list too.

| Column | What goes in |
|---|---|
| `time` | where it is in this video, in seconds or as `1:02:30`. The only one that has to be there |
| `end` | where it stops. Blank means a key pressed just after something happened, so the half minute before it counts |
| `weight` | how strong it is. Compared only within its own `source` |
| `source`, `note` | where it is from, and anything worth knowing |

| From | How to fill it in |
|---|---|
| notes made while recording | `time` only |
| Twitch clips | `time` is the clip's `vod_offset`, `end` is that plus its length, `weight` its views |
| YouTube Studio's retention curve | only the spikes, with the height as `weight` |

Times are counted from the start of this file. If it was cut out of a longer stream, take off what was cut away. What lies after the end is left out, and the run says so. A spreadsheet likes to turn `35:20` into 35 hours: make the column text before you type.

## What the program does by itself

It scores every run of whole sentences out of 100 with the weights above. It hears words and loudness and does not understand a joke.

| Part | Full marks for |
|---|---|
| opening | a first sentence that asks, orders, raises the stakes, names a number or speaks to the viewer. Starting on a word from `leaning` costs marks, because the viewer missed what it points to |
| energy | louder than the speaker's normal level |
| finish | ends on a finished sentence with a breath after it, and not on a question |
| reaction | a laugh, shout or cheer in or just after the moment |
| pace | about three words a second |
| clear | the transcriber was sure of the words |

A moment with a greeting or a plug in it, anything from `housekeeping`, loses 25.

The word lists are English. In another language only questions, numbers, loudness, pace and finish count.
