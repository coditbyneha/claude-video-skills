# plan.json format

| Top-level key | Meaning |
|---|---|
| `title` | Output name: letters, digits, `_` or `-`. Files: `out/<title>.mp4` and `out/<title>_no_text.mp4` |
| `clips` | `{"A": "/path/clip.mp4", ...}`. Any orientation or rotation works |
| `shots` | The edit, in order (see below) |
| `text` | Optional pop-in text groups (see below) |
| `accent` | RGB colour for `"accent"` text, e.g. `[80, 235, 130]` |
| `accent_palette` | Light-leak colours: `warm`, `green`, `blue`, `purple`, `red` or `gold`. Pick the subject's colour |
| `ambient_leak` | Soft light leak before the build (default 0.2; 0 turns it off) |
| `audio`, `out_dir`, `font` | Optional overrides (defaults: `work/audio.json`, `out`, Poppins Bold or DejaVu Sans Bold) |

## Shot keys

| Key | Meaning |
|---|---|
| `clip` | Clip letter |
| `src` | Start time inside the clip, in seconds |
| `beats` | Length in beats (0.5 is allowed). `"rest"` means until the end; the last shot always runs to the end |
| `speed` | 0.25 slow motion up to 8 timelapse (default 1) |
| `velocity` | `[slow, fast]` speed ramp on every beat, used from the drop on. `[0.35, 3.5]` is normal; `[0.5, 8]` suits a fast camera move |
| `outro_speed` | Speed once the outro starts (default 0.55) |
| `zoom` | `[start, end]` zoom over the shot, e.g. `[1, 1.1]` push in or `[1.08, 1]` pull out |
| `fy` | Vertical focus 0–1 used when zoomed in (0.44 keeps a subject in the upper half) |
| `cx` / `cy` | Crop centre 0–1 for landscape clips (`cx`) or extra-tall clips (`cy`) |
| `in` | Transition into this shot: `cut` (default), `zoom`, `spin`, `whipH`, `whipV`, `glitch`, `leak`, or `match` (no effect; use it for cover → reveal) |
| `split` | Use instead of `clip`: up to 3 bands `[{"clip", "src", "y"}]`, top to bottom, one sliding in per beat. `y` is the band's vertical crop focus 0–1 |
| `band_beats` | Beats between bands (default 1) |

**Footage used per beat at about 100 bpm:** velocity `[0.35, 3.5]` uses about 0.85 s; `[0.5, 8]` about 1.8 s; speed 8 about 4.8 s. The renderer warns when a shot runs past the end of its clip.

## Text group keys

| Key | Meaning |
|---|---|
| `lines` | 1–2 lines of `[text, "big" \| "small" \| pixel size, "accent" \| "white" \| [r, g, b]]` |
| `words_at` | Beat position of each word, in reading order (fractions allowed) |
| `until` | Beat position where the group disappears |
| `y` | Vertical centre 0–1 (default 0.365, clear of the Reels buttons) |

## Complete example

This is the Doom sketch reel. The analyser printed `build_index 10, drop_index 19, 52 beats`. Clip E is the dark-to-light reveal beside the reference. Clip F is one long take: blank page, a hand covering the lens, the reveal, then the hero shot.

```json
{
  "title": "Doom_Reel",
  "accent": [80, 235, 130],
  "accent_palette": "green",
  "clips": {"A": "/mnt/user-data/uploads/A.mp4", "C": "/mnt/user-data/uploads/C.mp4", "D": "/mnt/user-data/uploads/D.mp4",
            "E": "/mnt/user-data/uploads/E.mp4", "F": "/mnt/user-data/uploads/F.mp4", "G": "/mnt/user-data/uploads/G.mp4",
            "H": "/mnt/user-data/uploads/H.mp4", "I": "/mnt/user-data/uploads/I.mp4", "J": "/mnt/user-data/uploads/J.mp4"},
  "shots": [
    {"clip": "I", "src": 0.0, "beats": 4, "speed": 0.25, "zoom": [1.0, 1.1]},
    {"clip": "F", "src": 9.4, "beats": 2, "zoom": [1.06, 1.0]},
    {"clip": "C", "src": 1.0, "beats": 2, "speed": 8, "zoom": [1.0, 1.05]},
    {"clip": "A", "src": 0.5, "beats": 2, "speed": 8, "zoom": [1.0, 1.05]},
    {"clip": "D", "src": 4.0, "beats": 1, "speed": 2, "in": "zoom"},
    {"clip": "D", "src": 17.6, "beats": 1, "speed": 2, "in": "whipH"},
    {"clip": "C", "src": 20.0, "beats": 1, "speed": 8, "in": "glitch"},
    {"clip": "D", "src": 25.0, "beats": 1, "speed": 2, "in": "whipV"},
    {"clip": "D", "src": 19.2, "beats": 1, "in": "zoom"},
    {"clip": "A", "src": 8.0, "beats": 1, "speed": 3, "in": "glitch"},
    {"clip": "F", "src": 16.4, "beats": 2, "zoom": [1.0, 1.08], "in": "leak"},
    {"clip": "F", "src": 43.25, "beats": 3, "zoom": [1.0, 1.04], "velocity": [0.3, 3.2], "in": "match"},
    {"clip": "H", "src": 0.0, "beats": 2, "velocity": [0.35, 3.5], "in": "spin"},
    {"clip": "G", "src": 2.0, "beats": 1, "velocity": [0.35, 3.5], "in": "whipH"},
    {"clip": "J", "src": 2.4, "beats": 1, "velocity": [0.35, 3.5], "in": "glitch"},
    {"clip": "G", "src": 4.4, "beats": 2, "velocity": [0.5, 8], "in": "zoom"},
    {"clip": "E", "src": 6.5, "beats": 4, "velocity": [0.5, 4], "zoom": [1.12, 1.18], "fy": 0.44, "in": "leak"},
    {"clip": "I", "src": 16.6, "beats": 1, "velocity": [0.35, 3.5], "in": "whipV"},
    {"clip": "D", "src": 1.4, "beats": 1, "velocity": [0.35, 3.5], "in": "glitch"},
    {"clip": "D", "src": 21.0, "beats": 2, "velocity": [0.35, 3.5], "in": "spin"},
    {"split": [{"clip": "F", "src": 15.0, "y": 0.02}, {"clip": "G", "src": 2.0, "y": 0.5}, {"clip": "D", "src": 9.0, "y": 0.5}], "beats": 3, "in": "leak"},
    {"clip": "I", "src": 18.0, "beats": 1, "velocity": [0.35, 3.5], "in": "zoom"},
    {"clip": "J", "src": 3.4, "beats": 1, "velocity": [0.35, 3.5], "in": "whipH"},
    {"clip": "I", "src": 12.0, "beats": 1, "velocity": [0.35, 3.5], "in": "glitch"},
    {"clip": "H", "src": 3.0, "beats": 1, "in": "whipV"},
    {"clip": "D", "src": 9.0, "beats": 1, "velocity": [0.35, 3.5], "in": "zoom"},
    {"clip": "F", "src": 59.5, "beats": "rest", "velocity": [0.3, 3.0], "outro_speed": 0.45, "zoom": [1.08, 1.0], "in": "leak"}
  ],
  "text": [
    {"lines": [["DOOMSDAY", "big", "accent"], ["IS COMING…", "small", "white"]], "words_at": [0.2, 2, 3], "until": 3.9},
    {"lines": [["SO I DREW", "small", "white"], ["HIM FIRST.", "big", "accent"]], "words_at": [4.03, 4.5, 5, 6, 7], "until": 8.95}
  ]
}
```

Beat check: 4+2+2+2 = 10 reaches the build. The 6 one-beat build shots plus the 2-beat cover shot reach beat 18. The match shot starts one beat before the drop (beat 18) and uncovers at beat 19. After that, an 8-beat phrase starts every 8 beats (27, 35, 43); the hero holds, the split and the leaks sit on those beats.
