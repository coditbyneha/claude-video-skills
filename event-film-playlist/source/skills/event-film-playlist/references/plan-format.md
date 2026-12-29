# plan.json

Write it to `~/event_film_work/plan.json` (or `$EVENT_WORK/plan.json`). Clip numbers come from `init`. Times are seconds in the original video.

```json
{
  "title": {"host": "Sunrise Public School", "event": "Annual Day", "date": "14 February 2026"},

  "sections": [
    {"label": "Guest Welcome", "clips": [1, 2]},
    {"label": "Speeches", "clips": [3, 5]},
    {"label": "Dance Performance", "clips": [4]},
    {"label": "Food Stalls", "clips": [6, 7, 8]}
  ],

  "cuts": {
    "2": [[0.3, 11.2]],
    "6": [[2.1, 24.5], [31.2, 36.3], [49.3, 64.0]]
  },

  "skip": [9],

  "tall": {"7": ["crop", 0.40], "8": ["fill", 0.12]},

  "sound": {"speech": [3, 5], "music": [4], "talk": [6]},

  "cards": {"open": [6, 1.0], "close": [4, 60.0]},

  "parts": [
    {
      "title": "Our Guests",
      "sections": ["Guest Welcome", "Speeches"],
      "cover": [1, 14.0],
      "thumb": [1, 45.6]
    },
    {
      "title": "Performances and Stalls",
      "sections": ["Dance Performance", {"label": "Tasting the Food", "clips": [6, 7, 8]}],
      "cover": [4, 60.0],
      "glimpse": [[4, 5.4], [6, 21.5], [8, 8.0]],
      "thumb": [4, 7.6, "right"]
    }
  ]
}
```

| Key | Meaning |
|---|---|
| `title` | `host` is the school, company or family. `event` and `date` also name the film file. Leave a value `""` if unknown. |
| `sections` | Order of the full film. `label` appears for about 4 seconds on the section's first clip; `""` shows none. Each section fades in and out; clips inside it dissolve into each other. |
| `cuts` | The stretches to keep, in order. Several stretches are joined with a 0.4 s dissolve. A clip without an entry is kept whole, minus the shaky first 0.2 s and last 0.3 s. |
| `skip` | Clips left out on purpose. |
| `tall` | Vertical clips in the wide film. `["crop", y]`: a full-width 16:9 window starting `y` of the way down (0 to 0.68). `["fill", y]`: a larger 4:5 window on a blurred background, for people close to the camera. `["fit"]`: the whole vertical picture on a blurred background. |
| `sound` | `speech`, `talk`, `music` or `mute`. Anything else is treated as ambient sound. |
| `cards` | Which moment sits behind the opening and closing titles: `[clip, second]`. |
| `parts` | The playlist. Name a section by its label, or write a new one with its own `label` and `clips`, so parts can be grouped differently from the film. |
| `cover`, `glimpse`, `thumb` | `[clip, second]`. `glimpse` takes 2 to 4 moments, and its first one also supplies the sound. Add `"right"` to `thumb` to push a centred person to the right, away from the title. Good defaults are chosen when these are missing. |
| `thanks` | Text of the closing card. Default "Thank You". |
| `colour` | `"auto"` (default) or `"off"`. |
| `fix_dark` | `false` turns off the automatic lift of dark dips. |
| `make` | Switch outputs off, for example `{"clips": false}`. |

## One long recording

A single video can be used in several places. Call the pieces `1a`, `1b`, `1c` and give each its own cuts:

```json
{
  "title": {"host": "Sunrise Public School", "event": "Sports Day", "date": "10 January 2026"},
  "sections": [
    {"label": "March Past", "clips": ["1a"]},
    {"label": "Races", "clips": ["1b"]},
    {"label": "Prize Distribution", "clips": ["1c"]}
  ],
  "cuts": {"1a": [[12, 260]], "1b": [[300, 910], [955, 1400]], "1c": [[1460, 1980]]},
  "sound": {"music": ["1a"], "speech": ["1c"]}
}
```

## Choosing the crop for vertical clips

Read the number off the contact sheet: the window is as wide as the picture and about a third of its height. If the faces are roughly in the middle of the picture, start near `0.30` to `0.40`. For a crowd filmed from a balcony, `0.36` to `0.43` usually leaves out the sky. Check with `look film --at` and adjust.
