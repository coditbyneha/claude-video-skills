# event-film-playlist

Turns a folder of event videos into one full film and a playlist of short parts.

![Raw phone clips next to the edited event film](raw-and-edited.gif)

## Files in this folder

| File | What it is |
|---|---|
| [raw clips](raw%20clips) | Seven phone clips, about 1 minute in total |
| [edited.mp4](edited.mp4) | The full film, 48 seconds |
| [playlist thumbnails.jpg](playlist%20thumbnails.jpg) | The covers of the 3 playlist parts |
| [**event-film-playlist.skill**](https://github.com/coditbyneha/claude-video-skills/raw/main/event-film-playlist/event-film-playlist.skill) | The skill. Download this file and add it to Claude |
| [source](source/skills/event-film-playlist) | The same skill, open, so you can read what is inside |

## What you give and what you get

- **You give:** A folder of event videos, or one long recording.
- **You get:** Every clip trimmed and cleaned, one full film with titles, and 3 to 7 connected parts with thumbnails for YouTube.

## Say this

```text
Edit all the videos in this folder into one film and a playlist.
```

## How this skill works

1. Claude numbers your clips in the order you filmed them and looks at pictures from every clip.
2. It plans the film: short section names, what to keep and what to cut, such as shaky or blocked parts.
3. It gives every clip the same colours and sound level, and makes speech clearer.
4. It joins everything into one film with an opening title, section names, soft joins and a closing card.
5. It makes the playlist. Each part ends with a look at the next part and has its own thumbnail.
6. It checks the finished files for blur, dark moments and wrong lengths.

## Tips for a better result

- For many big videos, use the Claude desktop app and connect your folder. Then you do not have to upload them. Keep the laptop on and plugged in.
- Keep about 100 MB free for each minute of video.
- Tell Claude the real event name and date. It does not guess names.
- Are there children in the video? Ask the school or the parents before you post it.

> This sample took less than 3 minutes to make. The videos in this folder have no sound.

---

New here? The [workflow on the main page](../README.md#workflow) shows how to add a skill and use it.
