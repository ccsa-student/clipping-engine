# Passes - what each comparison with the plan found

Every pass went the same way: run real footage through, hold the result against [plan.md](plan.md), note what is off, fix it, render again. A number in brackets is a line of the plan.

The footage was public video: interviews, a video call, two code streams, a talk on slides, a stage show, a clip that was tall already, and seven games, six of them with a webcam.

## Where V1 stands

Met as written, except:

| Line | State |
|---|---|
| 3 | **Changed in pass 1.** The speaker goes under the screen only if that leaves a panel of 800 px or more. A shorter one looks better on top |
| 6 | **Not met for games.** The crop stays in the middle, clear of the webcam. Five ways of finding the action were tried on 19 stretches of play and none was right often enough. The storyboard shows where to slide it by hand |
| 12 | **Met, with one allowance.** When the only place clear of a face is low, captions go down to 450 px from the bottom. That is fine for an ordinary post and too low for a paid ad, and `check.md` says when it happens |
| 21 | **Renamed in pass 7.** The file is `make-clips.cmd`. Windows has a `clip` command of its own, and that ran instead |

One target was added by the owner during pass 3: about 90% of words landing close to where they are spoken is enough. Measured against a second transcription of the finished videos, half the captions start within 0.05 s and 90% within 0.35 s.

## Still rough

- Side-scrolling games: the hero often runs left of the crop.
- Webcams that are tiny in the recording look soft. The worst here was enlarged six times.
- A banner or label that spans a game is cut by a tall crop, and a caption may sit on a game's own text.
- White Shorts text on a pale wall is hard to read. That is how the app's own default looks.
- A cut or a dissolve in the original can leave half a second of something else at the start of a moment.
- One quick word on its own can flash by in a fifth of a second.
- The longest clip taken all the way was 13 minutes. For three hours, choosing takes about ten seconds and the sound fits into memory, but nobody has waited for all of it to be heard and framed.
- On Windows and a Mac only a short made-up clip has gone all the way through, on computers without a graphics card.
- Nobody has looked at the results inside the apps or imported a cut list into Premiere or Resolve. How those place a clip whose rate is not the timeline's is not known.
- Where the apps' buttons sit is measured by others, and they disagree by up to 100 px. A screenshot from a phone would settle it.
- The NVIDIA library was loaded on Linux, but on a computer without a card.
- Somebody who turns right away from the camera is not seen as a face, so for a second or two they can sit at the edge of the crop.
- Languages written without spaces, such as Japanese, Chinese and Thai, come out as one endless word, so they get no usable captions.
- The program hears loudness and wording. It does not get a joke. [02_pick](../stages/02_pick/CONTEXT.md) is where somebody who does should look.
- The studio's preview has the recording's own sound and colours. Loudness, bleeps and HDR are only right in the finished video.
- The studio has been used with recordings of up to a few minutes. How the list of sentences feels after three hours of talk is not known.
- Whether the moments chosen now do better once they are posted, nobody has measured.

## What each pass changed

### Pass 1 - the rough version

| Off | Now | Line |
|---|---|---|
| the webcam box was cut too tight, with a black gap beside it | the box is found on its real edges | 2 |
| a round webcam was cut off and blurry | it floats over the game as a circle | 2 |
| the same game was framed two ways | the whole clip decides, not the moment | 2 |
| the camera was lost when the face looked away | it is remembered for the clip | 2 |
| small print could not be read | it is enlarged until it can be, and banners no longer steer the crop | 3 |
| the crop moved every 1.75 s with a speaker who sways | it holds still | 4 |
| an interview was taken for a webcam | it is a stack of two | 5 |
| Shorts captions ran to three lines | two at most | 11 |
| speech without punctuation ran together | the transcriber is asked for punctuation | 11 |
| captions covered a chin | they may go lower when they have to | 12 |

### Pass 2 - screens and small faces

| Off | Now | Line |
|---|---|---|
| a code stream's camera panel showed the terminal's edge and banner | cut to the camera only | 2 |
| portraits inside a game were taken for webcams | a webcam has to be in the same place at several points of the clip | 2 |
| with two cameras over a game, the game was lost | the larger camera and the game | 2 |
| dark, quiet games were treated as slides | movement decides | 3 |
| captions broke in odd places | they break at commas and pauses | 11 |
| a title sat on a face that fills the frame | it moves to the clearest place | 12 |

### Pass 3 - speech

| Off | Now | Line |
|---|---|---|
| captions came early after a pause and hid dead air | words are trimmed to where they are heard | 8 |
| a pause split a sentence in two | it does so only if the next word starts like a new one | 11 |
| lines on a whiteboard were taken for a camera | all four edges have to be there | 2 |

### Pass 4 - the campaign run and the review page

| Off | Now | Line |
|---|---|---|
| code was cut through its words | the crop moves to a gap between them | 3 |
| a caption sat on the code | it sits on the line between the panels | 12 |
| corner marks took two lines, a title four | one and two | 10 |
| reels came out shorter than asked | length is counted after pauses are cut | 8 |
| the drawn app buttons overlapped | spaced as in the apps | 19 |

### Pass 5 - four more games

| Off | Now | Line |
|---|---|---|
| one person was stacked twice | one person, one panel | 5 |
| webcams with soft edges, or in front of a smooth wall, were missed | soft edges count, and so does a face that stays in its corner | 2 |
| a game character was taken for the streamer | the box seen most often in the clip wins | 2 |
| a strip of the webcam's border stayed in the game | the border is left out too | 2 |

### Pass 6 - watching them play

| Off | Now | Line |
|---|---|---|
| the webcam circle floated over clips the streamer played | such a clip is framed by itself, cut on the exact frame | 2 |
| the crop chased a lively speaker, 13 moves in 38 s | 5, and only for real changes of place | 4 |
| the webcam changed place between moments of one clip | one place per clip | 2 |
| a passport photo in a game failed the face check | small faces beside a large one do not count | 12 |
| the storyboard did not show where a crop came from | the original is under each frame, crops outlined | 13 |

### Pass 7 - using it as somebody else would

| Off | Now | Line |
|---|---|---|
| `clip.cmd` started Windows' own `clip` | renamed | 21 |
| "Welcome to the stream" was picked as a highlight | greetings and plugs are marked down | 9 |
| moving a pick's start or end left the old captions | captions follow | 13 |
| a moment added by hand needed seven fields | clip, start and end are enough | 13 |
| the stages only ran with one particular Python | any Python finds the right one | 21 |
| ffmpeg printed errors that meant nothing | silent | 21 |

### Pass 8 - the example runs, from scratch

| Off | Now | Line |
|---|---|---|
| in a short moment of a dark game the webcam was missed | six longer looks across the clip instead of four short ones, and a box found twice in the same place counts | 2 |
| a black band between webcam and game, where the game window did not fill the recording | black space round the game is left out | 2 |
| in a call, one person looking away turned two panels into one | both cameras stay, three at most | 5 |
| a stamp-sized picture of a face could be taken for the webcam | anything narrower than a tenth of the picture cannot | 2 |

### Pass 9 - somebody else tries to break it

A reviewer who had not seen the code fed it what real people have: odd file names, one-second clips, broken recordings, numbers changed by hand.

| Off | Now | Line |
|---|---|---|
| recordings that store a picture only when something changes ran out of step with their sound | the picture shown at a cut is the one that was on screen then | 8 |
| a clip nobody talks in, or one unreadable file, stopped the whole job | the first is picked by its loudest part, the second is left out by name | 6 |
| talk that fits no whole sentence lost its captions | it keeps them | 11 |
| one very long word stopped the render | text gets smaller until it fits | 10 |
| hashtags, colons and quotes typed into the files were lost or stopped it | text is taken as typed | 22 |
| after deleting a moment, post text sat on the wrong video | text stays with its moment | 16 |
| a render that was stopped left half pieces the next one used | only finished pieces count, and picture and sound have to be equally long | 23 |
| impossible times, unknown layouts and missing logos ended in a crash | a sentence that names them | 22 |
| a clip exported again, a new logo or a new text size was not noticed | it is | 22 |
| a one-word setting such as `bleep: damn` was read letter by letter | read as meant | 18 |
| the label check took `#adhd` for `#ad`, and words to avoid were not looked for on screen | whole words only, and on screen too | 17 |
| a graphics card the speech model cannot use stopped the job | the processor takes over | 21 |

### Pass 10 - the example runs again, and one for a campaign

| Off | Now | Line |
|---|---|---|
| words covered a restless speaker's face for four fifths of a clip | they go where the face is least of the time | 12 |
| a leaning speaker came close to the edge | more room on both sides, for about one more move a clip | 4 |
| the ad label could not be read on a pale wall in Shorts | it is a little larger and has an outline | 17 |
| small recordings were enlarged more than they had to be | the tallest crop there is, and no closer | 4 |
| one clip peaked at -0.8 dBTP once it was packed | the limiter leaves more room | 23 |

### Pass 11 - a review of the whole program, and choosing by what is said

| Off | Now | Line |
|---|---|---|
| with Python 3.15 the setup stopped in the middle, because the speech model has no version for it | it takes 3.12 to 3.14, and says so before it installs anything | 21 |
| a misspelled setting in a brief was ignored, so a rule was never checked | the run stops and names it, and otherwise lists what it understood | 17 |
| `- #podcast` on a line of its own, `[no]`, "at least 30" and "Top Right" were dropped or read as something else | read as meant, or refused with what to write instead | 17 |
| exporting one clip again threw away the crops set by hand for all of them | only that clip is framed again | 22 |
| HDR clips came out darker than on the phone, and on a Mac with ffmpeg from Homebrew not at all | white and skin are as bright as in an ordinary clip, and it no longer takes an ffmpeg with `zscale` if it is version 8 or newer | 1 |
| a bleep could let the first or last sound of the word through | it starts 0.15 s before the word and ends 0.15 s after it, covers a word cut off at the edge of a moment, and `check.md` lists each one to listen to | 18 |
| words taken for `yes` or `no` in the word lists never counted, and any loud speech counted as a reaction | they count, and a reaction is something loud while nobody talks | 13 |
| the agent was told to read only the lines around the program's own choice | it reads everything, nominates, asks each moment six yes or no questions, moves the edges, compares what is left, and writes down why | 13 |
| a moment could only be given in seconds, which nobody can read off a transcript | its first and last words will do | 13 |
| what viewers and the person recording had already marked was not used | markers in the recording stand in the transcript, and a `signals.csv` next to the clip counts | 13 |
| moving a moment and writing its words anew doubled the captions | they are kept as written | 13 |
| a banned word showed in the captions if a word was added behind it | it is starred | 18 |
| the program liked to end on an interviewer's question, before the answer | a question is no ending | 13 |
| "just make it" left the choice to the program even with an agent there | the agent chooses, then runs the rest in one go | 13 |

The choosing was tried on the transcripts of three public podcasts of about an hour (Chain of Thought, chainofthought.show, episodes 26, 45 and 58, CC BY 4.0). Three choices of five moments each: the program alone, an agent with the old instructions, an agent with the new ones. Two judges per episode, language models too, read them unlabelled, one in each order, and said which moments they would post.

| Chosen by | Would be posted, of 30 votes | Best set |
|---|---|---|
| the program alone | 0 | 0 of 6 |
| an agent, old instructions | 18 | 2 of 6 |
| an agent, new instructions | 22 | 4 of 6 |

So letting an agent read is what matters most. The new instructions are ahead by little, on few episodes, with judges that are the same kind of thing as the agent. The program had less to go on than usual, because a transcript has no loudness. Three lines of the table came out of this trial, the ones on doubled captions, ending on a question and "just make it", and so did some wording in 02_pick. The trial was not run again with them.

### Pass 12 - what the review had left for later

| Off | Now | Line |
|---|---|---|
| one Reels caption in five and one TikTok caption in sixteen ran under the app's buttons, counted on 1,650 captions from three podcasts | none does, and titles and marks that sit low keep clear too. More captions take two lines for it, 60% instead of 15% in Reels | 12 |
| the cut list ignored a camera's own timecode, counted every clip at the video's rate, and had frame numbers above 29 at 50 and 60 fps | it starts from the camera's timecode, says where numbers are skipped, and stays at 30 or below | 20 |
| a cut list cannot say at which rate each clip runs | `premiere.otio` and `resolve.otio` do | 20 |
| after a clip was moved, the cut list still named its old place | it is written again on every run that finds the clips | 20 |
| listening to one hour took 4.6 GB of memory, three hours about 10 | 1.4 GB for either. The sound is heard in stretches of ten minutes that meet in a pause | 21 |
| on Linux an NVIDIA card was never used, though its library had been installed | the library is found | 21 |
| a speech model that could not be downloaded or started, half an install, a missing ffmpeg, a brief in an old encoding, or anything unexpected ended in a page of code | one sentence, and the rest in `error.txt` in the run's folder | 22 |
| a failed check still counted as a success for whatever had started the program | exit code 1 | 17 |
| the tests only ran where somebody ran them | GitHub runs them on Linux, Windows and a Mac after every push, and takes a spoken clip all the way through on each, by `make-clips.cmd` on Windows | 21 |
| the code was public, but nobody was allowed to use it | it is under the MIT licence | - |

Hearing in stretches was compared on four and a half minutes of read English with a known text. In one piece 7.5% of the words were wrong, in stretches of 45 seconds 6.9%, so the joins cost nothing. The timeline files were read back with the OpenTimelineIO library, and the timecodes agreed with it on 100,000 numbers.

### Pass 13 - the studio together with pass 12

The studio was built before pass 12 and is now on top of it. It was driven in a browser against the real engine and against a quick stand-in for it.

| Off | Now |
|---|---|
| `titles: false` in `style.yaml` counted as yes once both were together | it is no, and `yes`, `true` and `on` are yes |
| a video that missed a check showed as a job that did not work | it shows as made, with what to fix |
| after two clips changed places, a draft kept its text but played the other clip | a draft belongs to its moment |
| a video made again could still play as it was before, because the browser had kept it | each version has an address of its own |
| changes to a moment were lost on the way to another area | they are kept until they are made or undone |
| two windows wrote over each other's records | they are put together, record by record |
| a change could write over what an agent had done since, and Clip did not show that an agent was working | it is refused with both versions still there, and Clip follows every job |
| one run that could not be read made the studio look as if it was not running | that run says why, and the others work |

### Pass 14 - using the studio

| Off | Now |
|---|---|
| Clip offered the program's own moments and no way to choose another | everything that was said is there to read, search, play and choose from, and an agent can be asked to choose |
| a dull sentence in the middle of a good story could not be taken out | it is struck out with a click, or with `without` in `picks.yaml` |
| to see a new title on a clip of 16 seconds took 53 | it is on the video after about half a second. The captions, their look, the cuts and the crop are too |
| the crop could only be changed as numbers in a file | it is dragged over the original, or moved with the arrow keys |
| the app's own buttons were only drawn on the review page | Clip draws them too |
| a button called "Publish" only made drafts, and the draft had no video to take along | it is called "Make drafts", and the video and the cover are next to the text |
| Plan and Publish showed everything as a list, a calendar and a board under each other | one of them at a time |
| your own work stood between invented examples, some under an invented name | the examples go once there is something of your own |
| a job said "Starting" for minutes, and copying a large file said nothing | both say what they are doing, and how far they are where that can be known |
| using the keyboard, you lost your place whenever a part of the page was drawn again | it is kept |
| the window behind the studio filled with errors when a browser stopped loading a video | it only shows real ones |

The preview was held against the finished video at four places of one clip, with a sentence struck out, a new title and a moved crop. The words sat on the same pixels to within one in a hundred, and the picture differed by less than 1%.

### Pass 15 - the program behind the studio

| Off | Now |
|---|---|
| swapping two clips made both again, two and a half minutes on a computer without a graphics card | they are moved, and it takes about seven seconds. Three clips, 65 s in all |
| a new title made the version without words again too, and cut its pieces anew | only the versions that show the title are made, from the pieces that are there. A clip of 16 s takes 28 s instead of 53 |
| every finished video was measured again after every change | it is measured once, for as long as it stays the same |
| Plan, Publish and Payment lived in one browser, and clearing its data deleted them | they are in `records.json`. What a browser still holds moves there the first time. A change made while the studio is stopped is saved later |
| recordings that were dropped in were copied and never removed, and a video could not be deleted | **Clean up** shows what takes up how much, and deletes after saying what goes |
| nobody could see whether the picks work | views are typed in on Publish, and **Results** says which kind of clip does better, or that it is too early to tell. Agents can read them |
| nothing opened the studio in a browser before a change went in | 21 tests do, on GitHub too |

Videos from before this pass have no note of what they were made from, so each is made once more the next time its run goes through. The times are from one run on four cores.

Not done: views are typed in, because the apps give them out only to programs they have approved. No limit in `results.js` has been held against real numbers yet.
