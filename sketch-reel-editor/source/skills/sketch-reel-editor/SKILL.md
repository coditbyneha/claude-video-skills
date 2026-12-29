---
name: sketch-reel-editor
description: Edit sketch, drawing or art-process videos plus a song into a beat-synced 1080x1920 Instagram Reel or YouTube Short with cuts on the beat, speed ramps, light leaks, flares, glow, zoom/spin/whip/glitch transitions, a split-screen moment and pop-in text, exported with and without text. Use when someone uploads art or drawing clips and music and asks for a reel, beat sync, transitions or effects.
---

# Sketch Reel Editor

Turns raw phone clips of an artwork (drawing process, close-ups, the finished piece, a reveal) and one song into a finished vertical reel. The scripts do all the heavy work; your job is to look at the footage once, pick the shots and write a small `plan.json`.

**Save tokens:** never rewrite the scripts. Look at one overview sheet, at most one strip, one preview and one render. Batch commands. Don't print big JSON.

## Steps

`S` = this skill's `scripts` folder (the base directory shown when the skill loads, plus `/scripts`). Work in the current directory (it creates `work/` and `out/`).

1. **Inspect the clips** (portrait, landscape and rotated phone clips are all handled):
   `python3 $S/look_clips.py overview /path/clip1.mp4 /path/clip2.mp4 ...`
   View `work/overview.jpg` once. Give the clips letters (A, B, C...) and note what each holds: drawing process, close-up detail, finished art, art beside its reference, a hand covering the lens, a page flip, blurry or dark parts to avoid.
   For a moment that must be frame-exact (usually the reveal), run `python3 $S/look_clips.py strip clip.mp4 START END 0.25` and view `work/strip.jpg`.
2. **Analyse the song:** `python3 $S/analyze_audio.py song.mp3` (options: `--length 30`, `--drop 79`, `--pre 11.5`, `--end 99`).
   It prints energy per second, the strongest drops, the chosen window and every beat as `index:seconds`, plus the build, drop and outro beat indices. It writes `work/audio.json` and `work/seg.wav`, the trimmed song, already checked not to be silent. Pick another drop with `--drop` when the person wants a different part of the song. A drop with a silence gap just before it is best for a reveal. When the window ends near the song's own ending, the reel ends with the music.
3. **Write `plan.json`** using the recipe below and `references/plan-format.md`, which has the schema and a complete example. Shots are laid one after another on the beat grid, so `beats` must add up to the beat indices printed in step 2.
4. **Preview:** `python3 $S/render.py plan.json --preview`. View `out/preview.jpg`, which shows one frame per shot plus the drop. Fix wrong, blurry or dark shots by changing `src`. Check that the text is readable.
5. **Render:** `python3 $S/render.py plan.json`. A 30-second reel takes about 3 minutes on 2 CPUs. It writes `out/<title>.mp4`, plus `out/<title>_no_text.mp4` when the plan has text. Each output's mean volume is printed; anything near -91 dB means silent audio, so do not deliver it.
6. **Deliver** both files and give a 3–5 line summary. If asked, add a caption. Instagram allows only **5 hashtags** per post or Reel (comments count toward that limit), so weave 5 specific ones into the caption.

## Recipe: what goes where

The analyser gives you `build_index`, `drop_index` and `outro_index`. Plan the beats like this:

| Part | Beats | Shots | Settings |
|---|---|---|---|
| Hook | 0 → 4 | The most striking image (the subject or reference on a screen, or the finished art), slow | `speed` 0.25–0.5, `zoom` [1, 1.1]; text group 1 pops in word by word |
| Story | 4 → build | Process: pen on paper, sketch growing | Timelapse `speed` 6–8 for long clips; 2 beats each; text group 2 |
| Build | build → drop−1 | Fast details: pen tip, eye, hands | 1 beat each, `speed` 1–3, a different `in` each cut (zoom, whipH, glitch, whipV) |
| Cover | the last 1–2 beats before the drop | A blank page, or a hand covering the lens | The screen darkens automatically during a silence gap |
| **Drop** | drop | The reveal of the finished art (a hand leaving the lens, lights coming on, art next to its reference) | Make the reveal frame land on the drop: `src` = reveal time − (drop time − shot start). Use `in: "match"` for the cut from the cover shot |
| After drop | drop → outro | 1–2 beat cuts with `velocity` [0.35, 3.5] (slow on the beat, fast between beats); a 4-beat hero hold every 8 beats; a `split` on one 8-beat phrase start | Vary `in`: `leak` on phrase starts, `spin` or `zoom` for big moves, `glitch` on close details, `whipH` or `whipV` on camera moves |
| Ending | outro → end | The best hero shot, `beats: "rest"` | `zoom` [1.08, 1]; slows down and fades out automatically |

These are added automatically: a zoom bump on every kick, a shake and colour split on snares, a glow pulse, flashes on bars, a flare and sweep on the drop, light leaks (`accent_palette`), a strobe before the gap, and fades.

Good habits:
- Never reuse the same moment twice.
- Avoid out-of-focus frames.
- Let landscape clips use `cx` to keep the hand and pen in the 9:16 crop.
- Keep text short: 2 lines, uppercase, with the key word in the accent colour.

## Pitfalls already handled (do not undo)

- **Audio:** the song is cut with `atrim` in `analyze_audio.py`. Putting `-ss` after `-i` together with `afade` silences the whole track.
- **Rotation:** ffmpeg rotates phone clips automatically. The scripts read the real orientation and crop to 9:16.
- **Hit timing:** hits fire half a frame early, so the flash lands on the drop frame and not one frame late.
- **Velocity:** it only runs after the drop. Before the drop, shots use `speed`. In the outro it switches to `outro_speed` (default 0.55).
