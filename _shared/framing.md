# Framing - how a wide picture becomes a tall one

![The six layouts, each with the original above and the result below](layouts.svg)

The program looks at each shot and chooses. To overrule it, write a name from this table into a pick's `layout` in `picks.yaml`.

| `layout` | What you get | Chosen by itself for |
|---|---|---|
| `auto` | the program's choice | everything, until you write another name |
| `full` | one crop, as tall as the original | one speaker, people sitting close together, action with no face in it |
| `stack` | a panel per person, in the order they sit | two or three people too far apart for one crop |
| `cam_top` | webcam across the top, the rest below | a webcam over a game, or over slides that need most of the height |
| `cam_under` | the screen above, whole and readable, the speaker below | a webcam over slides, code or a game that hardly moves, if that leaves the speaker 800 px or more |
| `cam_float` | the game fills the frame, the webcam is a circle over it | a round webcam over a game |
| `fit` | the whole picture at full width, words above and below it | small text and nobody on camera |
| `as_is` | nothing is cropped away | clips that are tall already |

## What holds in every layout

- A webcam that is lifted out is cropped away from where it was, so nobody appears twice.
- Black space round a game window is left out.
- One clip keeps its webcam in one place, in every moment taken from it.
- A clip played inside a stream is framed by itself, without the webcam.
- Eyes sit a little above the middle of their panel.
- A crop stays still until the person leaves it for more than a moment.
- Words sit on the line between two panels, or below the chin. Never on a face, and never under the app's buttons.

## Moving a crop by hand

`storyboard.jpg` shows every shot twice: the finished frame, and under it the original with the crops outlined in white. If an outline is in the wrong place, open `frames.yaml` and find the same shot. Each line under `crops` is one panel: left, top, width, height, in the original's own pixels. Changing the first number slides the crop sideways.

## Where it needs your eye

- **Games that scroll sideways.** With no clear sign of where to look, the crop stays in the middle, and the hero often runs left of it. Slide it.
- **Small webcams.** One that is 180 px wide in the recording is enlarged six times and looks soft. `check.md` names every clip this happens to. `cam_float` shows it at half that size.
- **Labels at the edge of a game.** A tall crop shows a third of a wide picture, so a banner across the whole screen is cut.
