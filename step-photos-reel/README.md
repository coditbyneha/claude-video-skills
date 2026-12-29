# step-photos-reel

Turns one photo for each step into a RAW and AFTER EDIT reel. Good for recipes and DIY.

![Six recipe photos next to the finished reel](raw-and-edited.gif)

## Files in this folder

| File | What it is |
|---|---|
| [raw photos](raw%20photos) | Six photos: carrots, coconut, kadhai, sugar, khoya and the finished halwa |
| [edited.mp4](edited.mp4) | The finished reel, 27 seconds |
| [**step-photos-reel.skill**](https://github.com/coditbyneha/claude-video-skills/raw/main/step-photos-reel/step-photos-reel.skill) | The skill. Download this file and add it to Claude |
| [source](source/skills/step-photos-reel) | The same skill, open, so you can read what is inside |

## What you give and what you get

- **You give:** 5 to 9 photos, one for each step, with the finished result last. Your name and @handle, if you want them on the reel.
- **You get:** One vertical reel, 25 to 40 seconds long.

## Say this

```text
Make a reel from these step photos, in this order. The dish is Gajar ka Halwa. My name is ___ and my handle is @___.
```

## How this skill works

1. Claude puts your photos on one sheet and checks the order, the crop and any blurred photo.
2. It writes a short label for each step, such as ADD SUGAR. You can also give your own labels.
3. The left side shows your photo as it is. The right side shows the same photo with a natural edit: better light, a little warmth and more colour.
4. Both sides move slowly in the same way, so the difference is easy to see.
5. The reel opens with the finished dish and ends with READY!, the dish name and your handle.

## Tips for a better result

- Take upright photos. A wide photo shows only its middle part.
- The reel has no sound. Add a song in Instagram, or give Claude an mp3.
- Is the edit too strong? Say “make the edit softer”.
- Test it with the six photos in this folder.

---

New here? The [workflow on the main page](../README.md#workflow) shows how to add a skill and use it.
