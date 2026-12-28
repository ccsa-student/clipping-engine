---
weights: {opening: 35, energy: 20, finish: 15, reaction: 10, pace: 10, clear: 10}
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

The script scores every run of whole sentences out of 100 with the weights above. It hears words and loudness. It does not understand a joke, so read its picks before trusting them.

| Part | Full marks for |
|---|---|
| opening | a first sentence that asks, orders, raises the stakes, names a number or speaks to the viewer. Starting on a word from `leaning` costs marks, because the viewer missed what it points to |
| energy | louder than the speaker's normal level |
| finish | ends on a finished sentence with a breath after it |
| reaction | a laugh, shout or cheer in or just after the moment |
| pace | about three words a second |
| clear | the transcriber was sure of the words |

A moment with a greeting or a plug in it, anything from `housekeeping`, loses 25.

What to look for when you read them yourself:

1. **It stands alone.** Someone who saw nothing else understands it.
2. **It turns.** A question gets its answer, a claim its reason, a setup its punchline. Move `end` until the turn is inside.
3. **It starts late.** Move `start` past the greeting and the run-up.
4. **The first moment is the strongest line in the whole video**, not the earliest.

The word lists are English. In another language only questions, numbers, loudness, pace and finish count.
