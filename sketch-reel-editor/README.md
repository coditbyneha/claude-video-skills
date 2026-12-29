# sketch-reel-editor

Turns your drawing clips and one song into a reel, with cuts on the beat.

![Raw drawing clips next to the edited reel](raw-and-edited.gif)

## Files in this folder

| File | What it is |
|---|---|
| [raw.mp4](raw.mp4) | The phone clips, before editing |
| [edited.mp4](edited.mp4) | The finished reel, 31 seconds |
| [**sketch-reel-editor.skill**](https://github.com/coditbyneha/claude-video-skills/raw/main/sketch-reel-editor/sketch-reel-editor.skill) | The skill. Download this file and add it to Claude |
| [source](source/skills/sketch-reel-editor) | The same skill, open, so you can read what is inside |

## What you give and what you get

- **You give:** Phone clips of your drawing: the reference, the blank page, the drawing, close-ups and the finished art. One song (mp3).
- **You get:** Two vertical videos (1080 × 1920): one with text and one without text.

## Say this

```text
Edit my sketch reel to this song. Beat sync with effects.
```

## How this skill works

1. Claude looks at every clip and notes what it shows: blank page, drawing, close-up or finished art.
2. It measures the song and finds the beats, the build-up and the drop.
3. It places the shots on the beats: a slow start, the drawing sped up, fast close-ups, and your finished art exactly on the drop.
4. It makes one preview picture and changes any blurred or dark shot.
5. It makes the final video with zooms, flashes, light leaks and short text. A 30-second reel takes about 3 minutes.

## Tips for a better result

- Cover the lens with your hand over the blank page. Then move your hand away over the finished drawing. The skill uses this for the reveal.
- Film upright and keep the drawing sharp.
- Do you want another part of the song? Tell Claude the time, for example “use the drop at 1:19”.

> The videos in this folder have no sound, because the song belongs to its maker.

---

New here? The [workflow on the main page](../README.md#workflow) shows how to add a skill and use it.
