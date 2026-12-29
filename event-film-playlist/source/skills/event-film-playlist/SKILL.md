---
name: event-film-playlist
description: Edits a folder of raw event videos (school function, annual day, sports day, fete, wedding, office or family event) into trimmed clips, one full film in programme order, and a connected YouTube playlist in parts, with matching titles, "coming next" endings, clear speech and thumbnails. Use it whenever someone shares event footage or a folder of phone videos and wants them edited, combined, arranged, split into parts or made into a playlist, even if they only say "edit each and join them" or "make 5 parts".
---

# Event film and playlist

Takes many raw clips, or one long recording, and makes up to three things:

1. **Separate clips:** every video trimmed, colour-corrected and levelled. Vertical ones stay vertical.
2. **Full film:** all of it in the order of the day, with an opening title, section names, soft joins and a closing card.
3. **Playlist parts:** the same footage as 3 to 7 connected videos ("Part 2 of 5"). Each part ends with a glimpse of the next one and has a matching thumbnail.

`scripts/event_film.py` does the technical work. You do the part that needs eyes and judgement: look at the footage, decide the order and the cuts, and check the result. The slow step (rendering each clip once) is saved, so changing titles, order or parts later takes minutes, not hours.

The result should look like a careful person edited it: plain cuts and short dissolves, real sound, simple titles. No flashy effects, no added music unless asked.

## 1. Set up where the videos are

Video files are huge, so work where they are instead of moving them.

**On the person's computer** (a connected folder, reached with the `device_bash` tool):
1. Copy `scripts/event_film.py` and the three files in `assets/fonts/` into `/mnt/user-data/outputs/event-tool/`.
2. Send all four to `<their folder>\_to_delete\event-tool\` with `device_commit_files`.
3. In `device_bash`, the tool is then at `"$HOME/mnt/<folder name>/_to_delete/event-tool/event_film.py"`. It finds the fonts beside itself.

Each `device_bash` call stops at 180 seconds and nothing keeps running afterwards, so call it with `timeout_ms: 180000` and the tool's default `--limit 150`. Put four or five identical `go` calls in one message; they run one after another. Tell the person once to keep the computer plugged in, awake and online. If it drops offline, wait a few minutes and try again; finished work is kept and the next `go` carries on from there.

If no folder is connected, ask the person to add the folder with the videos in the Claude desktop app.

**Attached to the chat:** run the script here from the skill folder, with `--limit 500`.

Check free space first (`df -h ~`). The work folder needs about 100 MB per minute of footage. It is `~/event_film_work`; set `EVENT_WORK` to move it.

## 2. The steps

```bash
T="path/to/event_film.py"
python3 "$T" init --src "FOLDER WITH VIDEOS"   # numbers the clips in the order they were shot
python3 "$T" sheets                            # contact sheets; repeat until it lists the sheet files
# look at every sheet, then write ~/event_film_work/plan.json
python3 "$T" plan                              # checks the plan, prints order and lengths
python3 "$T" go                                # repeat until it prints ALL DONE
python3 "$T" scan                              # finds blur, camera swings and dark moments
python3 "$T" look film                         # one picture every 5 s; add --at 12:20-12:40@0.5 for a close look
python3 "$T" cards                             # titles, glimpses, closing card and thumbnails on one sheet
python3 "$T" verify                            # reads every finished file back
```

On the person's computer, write `plan.json` with a heredoc inside `device_bash`. Pictures are saved in `<folder>/_to_delete/check/`; bring them over with `device_stage_files` to look at them. Finished videos go to `<folder>/Edited/`. Originals are never changed.

When the first `go` prints its estimate, tell the person roughly how long is left. 4K phone clips take about 2 to 4 minutes per minute of footage on a laptop.

## 3. Plan the edit

Look at all the contact sheets before writing the plan. The first picture of each clip has a green tag with its number. Read `references/plan-format.md` for the full format and an example.

**Order and sections.** Follow the order of the day. Group clips into sections with short, plain names for what is visible ("Lamp Lighting", "Prize Distribution"). Move a clip only when it clearly belongs with another, such as two garlanding shots, and mention it later. Every clip must be used or listed in `skip`, so nothing goes missing silently.

**Cuts.** Remove what a viewer would be annoyed by: the camera swinging to the floor or sky, someone blocking the lens, focus hunting, walking between places, long stretches where nothing changes. Keep every activity, whole performances and whole speeches. If in doubt, keep it, because the people in it will look for themselves. Start about 0.2 s in and stop about 0.3 s before the end, where phones shake. Each kept piece must be at least 1 second.

**Speech.** Never cut inside a sentence. `pauses CLIP FROM TO` lists quiet moments to cut at.

**Vertical clips** in the wide film: `crop` for crowds and dances filmed from a distance, `fill` for people standing close, so nobody loses their head. The number says how far down the picture the window starts.

**Sound.** Mark clips as `speech` (microphone or a clear speaker), `talk` (people chatting near the phone), `music` (songs, dance, prayers sung aloud) or leave them as ambient. Speech gets noise and echo reduction, so do not use it on music.

**Titles.** Use only names you can see on a banner or were told. Never guess a school, person, award or date; the date can come from the file names. If the event's proper name is unknown, use a plain one such as "School Function" and ask for the real name in the final message. Titles may be in Hindi if a Hindi font is present.

**Parts.** Follow the person's own split if they gave one. Otherwise group by theme (guests, speeches, performances, stalls, celebration). For each part choose a `cover` (title background), three `glimpse` moments (shown at the end of the part before) and a `thumb`. Good glimpses are lively and steady. For a speech, start the first glimpse at the beginning of a strong, complete sentence.

**Children and privacy.** Do not name or identify anyone from their face. Prefer group shots for thumbnails, and avoid ones where a child's name is readable.

## 4. Check, then fix

1. Run `scan`. Each finding gives the time in the film, the clip number and the time in the original. Look closely with `look film --at ...` before changing anything, because a quick pan or a dance move can be fine.
2. Look through `look film`: wrong order, blocked views, dull stretches, heads cut off.
3. Look at `cards`: titles readable, not covering a face, spelling right.
4. Change `plan.json` and run `go` again. Only the changed clips are rendered again.
5. Finish with `verify` until it prints ALL CHECKED with 0 problems.

Dark dips caused by phone auto-exposure are evened out automatically. If a clip is meant to be dark, set `"fix_dark": false`.

## 5. Tell the person

Keep it short, in their own style of language:
- where the files are, the length of the film and each part
- what was removed in general terms, and any clip that was moved or left out
- that you checked the picture and measured the sound but cannot judge it by ear, so they should play it once
- before posting publicly: songs in the background may be claimed for copyright, and if children are visible the school or parents should agree
- originals are untouched, and `_to_delete` only holds working files
- a title pattern for uploads: `Event 2026 | Part 1: Title | Host`

## 6. Changes afterwards

| They ask for | Do this, then run `go` and `verify` |
|---|---|
| Another name, date or section title | edit `title`, `label` or part `title` |
| Different parts, or a playlist after the film | edit or add `parts` |
| A clip removed, shortened or moved | edit `skip`, `cuts` or the `clips` order |
| More videos added to the folder | `init` and `sheets` again; clip numbers can shift, so update the plan |
| Only the playlist, or only the film | `"make": {"clips": false, "film": false, "parts": true}` |
| One long recording split up | name the pieces `1a`, `1b` ... and give each its own `cuts` |

Renamed outputs leave the old files behind. `go` lists them so you can tell the person which are safe to delete.

## If something goes wrong

- **RUN AGAIN** is normal: more work is left.
- **A video cannot be read:** `init` names it. Tell the person; it is probably damaged or still copying.
- **"Hindi titles need a Hindi font":** put `NotoSansDevanagari-Bold.ttf` beside the script, or use English.
- **Work folder gone in a new chat:** the finished files are safe, but editing further means running `init`, `sheets` and `go` again. Keep a copy of `plan.json` in `<folder>/_to_delete/` so the decisions are not lost.
