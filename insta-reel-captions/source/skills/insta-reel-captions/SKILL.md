---
name: insta-reel-captions
description: Turn a talking-head phone video into a polished Instagram Reel in one fixed house style. Transcribe the voice (English, Hindi or Hinglish) into timed white captions, give an editable .srt, add a cinematic grade and clean audio, and export 1080x1920 with no cuts. Use when asked to add text or captions from the voice, make a video reel-ready or professional for Instagram, or fix the captions on such a video.
---

# Insta Reel Captions

One fixed recipe, so every video gets the same caption style, look and sound in any chat. Everything runs through `scripts/reel.py` in this skill's folder (the folder path is shown as the base directory when the skill loads). Use it as it is. Don't improvise fonts, filters, timings or encoder settings.

## House rules (change only when the user asks in this chat)
- Keep one continuous take. Never cut, trim, split, jump-cut, speed up or reorder the video: cuts make it look like mistakes were removed.
- Captions follow the voice. They are white, one line each, with no coloured or highlighted words, no emojis and no boxes.
- No music, intro, logo, watermark or branding unless the user asks.
- Deliver a 1080×1920 H.264 MP4 at the source frame rate, plus the editable .srt.

## Steps
Run everything from the working directory, with `R=<skill folder>/scripts/reel.py`.

1. **Setup.** Run `pip install -q --break-system-packages sherpa-onnx faster-whisper`. Check the video with ffprobe for an audio stream and the duration. If there is no audio, tell the user captions can't come from the voice. For videos over about 2 minutes, run `transcribe` and `render` in the background with nohup and poll.
2. **Transcribe.** `python3 $R transcribe VIDEO` prints each phrase with its time and saves `reel_work/segs.json`. The model (Whisper large-v3-turbo, about 560 MB) downloads once from the official sherpa-onnx release on GitHub.
   - If that download is refused, call add_repo (owner k2-fsa, repo sherpa-onnx, access read) once and retry.
   - If it's still refused, rerun with `REEL_ENGINE=fw`, which needs huggingface.co.
   - If both fail, ask the user to have huggingface.co and *.hf.co allowed (Team admin: claude.ai → Organization settings → Capabilities, then start a new chat) or to paste the words. Don't look for the model anywhere else.
3. **Hindi parts.** When English is detected, Whisper *translates* Hindi speech into English (for example "Hindi is my mother."). For any phrase that may be Hindi, run `python3 $R redo hi S-E [S-E ...]` and the same with `en`, on windows of 6–11 s. Shorter windows hallucinate, and if a decode loops, split the window. Use the reading that is most consistent across decodes, and note the lines you're unsure of.
4. **Write `captions.json`** (format below) by the caption text rules. Then run `python3 $R captions captions.json /mnt/user-data/outputs/NAME_captions.srt`, where NAME is the video's file name without its extension.
5. **Check once.** Run `python3 $R check VIDEO T1 T2` with times inside the two longest captions, then view `reel_work/check.jpg`. Every caption must sit on one line, between the chin and the chest or mic. If one wraps, shorten that chunk and redo step 4. If the script warns that Poppins Bold is missing, tell the user the captions will use a fallback font.
6. **Render.** `python3 $R render VIDEO /mnt/user-data/outputs/NAME_reel.mp4` removes rumble and hiss, levels the audio to −14 LUFS, applies the grade and burns in the captions, then prints one check line. The duration must match the source within 0.1 s, and loudness must be about −14 LUFS.
7. **Deliver** both files with SendUserFile. Reply in a few short lines covering:
   - what the reel has;
   - any lines to double-check, with timestamps;
   - how to edit: change the .srt in any text editor, import it onto the *original* video in CapCut or Premiere, or send the fixes to Claude;
   - the tip to turn on Instagram's *Upload at highest quality* (Settings → Data usage and media quality).

## Caption text rules
- Clean verbatim: keep the speaker's words. Fix only small slips in tense, agreement or word order ("I'm just create" → "I just created", "after some while" → "after a while"), and drop stutters, repeats and fillers. Never add or reword ideas.
- Write English speech in English. Write Hindi speech in Roman Hinglish, never in Devanagari or as a translation: main (मैं), mein (में), hai, hain, hoon, toh, ke baare mein, bolungi, karti hoon, matribhasha. English words inside Hindi stay in English (video, start, right, use, words). Keep the speaker's gender forms.
- One line per caption, at most 24 characters (hard limit 27). Split at natural phrase breaks, never inside a name.
- Use sentence case: capitalize sentence starts, names and titles (Blue Lock, Hindi, English). Keep commas and question marks.
- Write greetings and names exactly as said ("Jai Hind!").

## captions.json
Write one entry per phrase from `segs.json`, merging or splitting phrases only when needed, with `chunks` in spoken order. The script spreads chunk times by letter count and snaps them to tiny pauses. Add `anchors` (inner boundaries in seconds, one fewer than the chunks) only where `redo` windows show when chunks really start, as in long mixed-language phrases.
```json
{"segments": [
 {"start": 0.27, "end": 1.01, "chunks": ["Jai Hind!"]},
 {"start": 5.13, "end": 8.76, "chunks": ["mindset, motivation,", "discipline-related", "content, right?"]},
 {"start": 32.04, "end": 36.6, "chunks": ["toh using Hindi, right?", "Ab Hindi mein bolungi.", "Cheezon ko toh aapko"], "anchors": [34.0, 35.4]}
]}
```

## Later edits
- For text fixes, edit `captions.json` and rerun `captions` and `render`.
- If the user sends an edited .srt, run `python3 $R srt2ass EDITED.srt`, then `render`. This keeps their text and timing exactly. In a new chat, this needs only the video and the .srt.
- A one-off style request applies to that video only. If the user wants it every time, offer to update this skill.
