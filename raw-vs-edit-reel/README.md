# raw-vs-edit-reel

Shows your raw photo or clip and the AI-edited clip side by side in one reel.

![A raw store photo, the AI clip and the finished side-by-side reel](raw-and-edited.gif)

## Files in this folder

| File | What it is |
|---|---|
| [raw photo.png](raw%20photo.png) | The raw photo of the store |
| [ai clip.mp4](ai%20clip.mp4) | The clip made from it in an AI video tool |
| [edited.mp4](edited.mp4) | The finished reel, 5 seconds |
| [**raw-vs-edit-reel.skill**](https://github.com/coditbyneha/claude-video-skills/raw/main/raw-vs-edit-reel/raw-vs-edit-reel.skill) | The skill. Download this file and add it to Claude |
| [source](source/skills/raw-vs-edit-reel) | The same skill, open, so you can read what is inside |

## What you give and what you get

- **You give:** Your raw photo or clip, and the AI clip that you made in a tool such as Kling, Runway or Veo. A song, if you want one.
- **You get:** One vertical reel: RAW on the left, AFTER EDIT on the right and a little bigger.

## Say this

Only raw clips? Send this first:

```text
Plan a RAW vs AFTER EDIT reel from my clips.
```

Raw and AI clips ready? Send this:

```text
Build a RAW vs AFTER EDIT reel from these raw and edited clips.
```

## How this skill works

1. Plan: Claude matches your raw clips to a shot list and writes a prompt for each AI clip.
2. You make the AI clips in your AI video tool. Claude does not make them.
3. Build: Claude pairs the clips by number, 01_raw with 01_edit, and puts each pair side by side on a white page.
4. If you give a song, the cuts move to the nearest beat and the sound gets a normal level.
5. It checks a preview picture: the same shot on both sides, nothing cut off and clear titles.

## Tips for a better result

- Make the AI clip from the same photo and the same angle.
- Look for strange hands, wrong logos and broken text in the AI clip before you use it.
- Name your files by shot number: 01_raw.mp4, 01_edit.mp4.
- Test it with the raw photo and the AI clip in this folder.

---

New here? The [workflow on the main page](../README.md#workflow) shows how to add a skill and use it.
