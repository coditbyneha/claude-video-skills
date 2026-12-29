# smart-video-editor-pro

Cuts, joins, crops, resizes or speeds up any video. You only say what to change.

![A 30-second film next to the 20-second edited film](raw-and-edited.gif)

## Files in this folder

| File | What it is |
|---|---|
| [raw.mp4](raw.mp4) | The film before editing, 30 seconds |
| [edited.mp4](edited.mp4) | The film after editing, 20 seconds. The middle part is gone |
| [**smart-video-editor-pro.skill**](https://github.com/coditbyneha/claude-video-skills/raw/main/smart-video-editor-pro/smart-video-editor-pro.skill) | The skill. Download this file and add it to Claude |
| [source](source/skills/smart-video-editor-pro) | The same skill, open, so you can read what is inside |

## What you give and what you get

- **You give:** One or more videos, and what to change.
- **You get:** The edited video. Your original file stays the same.

## Say this

This line made the sample:

```text
Split at 0:10 and 0:20, remove the second part and join the rest.
```

More lines to try:

```text
Cut the first 5 seconds and make it 9:16 for Instagram.
```

## How this skill works

1. Claude checks the length, size and sound of your video.
2. It turns your line into a plan: what to keep, what to cut and what to change.
3. It makes the cuts at the exact times.
4. It joins the parts and keeps the sound in step with the picture.
5. It checks the new length and sends you the file.

## Tips for a better result

- Give exact times for a clean cut.
- You can ask for many changes in one line.
- You can also say “fade in at the start”, “make it 2x faster” or “join these 3 clips”.
- Test it with raw.mp4 in this folder.

---

New here? The [workflow on the main page](../README.md#workflow) shows how to add a skill and use it.
