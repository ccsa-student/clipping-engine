# Runs - one folder per job

[01_watch](../stages/01_watch/CONTEXT.md) makes `{date}-{name}/`, named after the clips' folder, or after the first clip. It holds `run.yaml` (which clips, which shape), a folder per stage, and for a paid campaign the `brief.md` that lay next to the clips. The program copies that in. Later changes go into the copy.

Status is what exists:

| Exists | Then |
|---|---|
| `01_watch/{clip}.txt` for every clip in `run.yaml` | the clips have been listened to |
| `02_pick/picks.yaml` | the moments are chosen. With `shortlist.md` beside it, by an agent that read everything, and otherwise by the program |
| `03_frame/storyboard.jpg` | they are framed |
| `04_render/{video}/clean.mp4` for every video | they are rendered |
| `05_post/check.md` with `pass` on its first line | they are ready for a person to review and post |
| `error.txt` | the last run stopped at something unexpected, and this is where. The next run takes it away |

The clips are not copied, except the ones dropped into the studio. Leave them where they are until the run is done with. Nothing in here goes to git. Delete a run's folder once its videos are posted, or use **Clean up** in the studio, which takes the working files and the copies along.
