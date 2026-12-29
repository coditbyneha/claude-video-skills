# insta-reel-captions

Adds clean white captions to a video of you talking. Hindi words are written in English letters.

![A talking video without captions next to the same video with captions](raw-and-edited.gif)

## Files in this folder

| File | What it is |
|---|---|
| [raw.mp4](raw.mp4) | The talking video, before editing |
| [edited.mp4](edited.mp4) | The same 12 seconds with captions, better colour and clean sound |
| [**insta-reel-captions.skill**](https://github.com/coditbyneha/claude-video-skills/raw/main/insta-reel-captions/insta-reel-captions.skill) | The skill. Download this file and add it to Claude |
| [source](source/skills/insta-reel-captions) | The same skill, open, so you can read what is inside |

## What you give and what you get

- **You give:** One video of you talking, in English, Hindi or both.
- **You get:** Your video with captions, ready for Instagram (1080 × 1920), and a caption file (.srt) that you can edit.

## Say this

```text
Add captions to this video and make it ready for Instagram.
```

## How this skill works

1. Claude turns your voice into text and saves the time of each phrase.
2. It checks the Hindi parts again and writes them in English letters, such as “target bana lo”.
3. It makes short captions: one line each, up to 24 letters. Small slips are fixed, but your words stay yours.
4. It checks two pictures, so the text sits below your face.
5. It cleans the sound, improves the colours and adds the captions. It never cuts your video.

## Tips for a better result

- Speak clearly and stay close to the mic.
- To change a word, edit the .srt file and send it back with your original video.
- In a new chat it first downloads a speech model (about 560 MB), so wait a little longer.

## If something goes wrong

| Problem | What to do |
|---|---|
| The speech model does not download | On a paid plan, open Settings, then Capabilities. Add `huggingface.co` and `*.hf.co` to the allowed websites and start a new chat. On the Free plan, type the words of your video in the chat. |

> The sample videos show only the lower part of the picture.

---

New here? The [workflow on the main page](../README.md#workflow) shows how to add a skill and use it.
