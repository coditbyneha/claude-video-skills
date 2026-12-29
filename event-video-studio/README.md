# event-video-studio

Edits one long event recording into highlights, a full video or one clip for each activity.

![One long recording next to the short highlights video](raw-and-edited.gif)

## Files in this folder

| File | What it is |
|---|---|
| [raw.mp4](raw.mp4) | One recording, 65 seconds |
| [edited.mp4](edited.mp4) | The highlights, 15 seconds |
| [**event-video-studio.skill**](https://github.com/coditbyneha/claude-video-skills/raw/main/event-video-studio/event-video-studio.skill) | The skill. Download this file and add it to Claude |
| [source](source/skills/event-video-studio) | The same skill, open, so you can read what is inside |

## What you give and what you get

- **You give:** One long recording (25 minutes to 2 hours or more) and the activities that you want.
- **You get:** Highlights, a full event video or activity clips, in 16:9, 9:16, 1:1 or 4:5.

## Say this

```text
Create a 10-minute Sports Day highlights video from this one-hour recording.
```

## How this skill works

1. Claude checks the length, size and sound of the recording.
2. It looks at pictures from the whole recording and finds the activities.
3. It writes a plan with the start and end time of each part to keep.
4. It cuts the parts, joins them smoothly and adds titles.
5. It checks the final length, the order, the titles and the sound.

## Tips for a better result

- Do you know the times? Write them, for example “the race is from 12:30 to 18:00”.
- Tell Claude which activities matter most to you.
- Do you have many separate clips? Use [event-film-playlist](../event-film-playlist).
- It never identifies students. Ask the school before you post a video.

> This is a short sample, so you can see the idea. A real event recording is much longer.

---

New here? The [workflow on the main page](../README.md#workflow) shows how to add a skill and use it.
