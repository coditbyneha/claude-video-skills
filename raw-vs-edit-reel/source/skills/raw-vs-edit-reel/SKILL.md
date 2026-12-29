---
name: "raw-vs-edit-reel"
description: "Plan and build RAW vs AFTER EDIT split-screen reels in the 11-shot store-launch style: shot list, matching AI-effect prompts, then raw + edited clips composited into a post-ready 9:16 MP4."
---

# RAW vs AFTER EDIT reels (11-shot store-launch style)

The reel this skill reproduces: a 37-second split screen. The untouched clip plays on the left ("RAW") and the AI-enhanced version on the right ("AFTER EDIT"). It walks through a store launch in 11 shots: outside, the sign, inside, the posters and screen, the products, and the phone box in hand. Use this shot list and these effects by default. Don't swap in other shot types or unrelated examples.

Two jobs:
- **Plan**: the user has raw clips (or is about to shoot). Match their clips to the 11 shots, say what's missing, and give the ready prompt for each shot's effect. Claude can't generate the AI video itself; the user makes it in an AI video tool (Kling, Runway, Veo, Higgsfield or similar).
- **Build**: the user has raw clips + AI clips. Composite them with the script below.

Only raw clips uploaded → Plan. Raw + AI clips → Build. Don't make the user explain the style; it's all here.

## The 11 shots (keep this order)

| # | On screen | RAW shot to film | AFTER EDIT effect |
|---|---|---|---|
| 1 | 7.5 s | **Store front, wide**: from across the street, the whole front in frame, camera still | Building builds itself from a bare concrete shell, the sign appears as a glowing hologram, the red carpet rolls out |
| 2 | 3 s | **Store sign, low angle**: looking up at the sign, trees in frame | Slow push-in on the lit 3D letters |
| 3 | 1 s | **Promo stand at the door** | Same shot, colour-graded only (no AI) |
| 4 | 3 s | **iPhone poster on the wall**, front-on, poster fills the frame | The phone on the poster turns into an X-ray and its parts fly apart with light streaks |
| 5 | 3 s | **TV display unit**, front-on, screen off | TV turns on with a blue energy burst and light beams |
| 6 | 3 s | **Box in hand**: iPhone box held at chest height, display wall behind | Phone rises out of the box, then splits into its parts with glowing rings |
| 7 | 3.5 s | **Shelf of iPhone and iPad boxes**, front-on, whole shelf in frame | Phones fly out and float in a ring |
| 8 | 2.5 s | **Wall of phone cases**, side angle | Cases fly off the wall towards the camera |
| 9 | 4 s | **"PRO" poster + Mac table**, angled | MacBook lifts up, opens and closes by itself, waveform on its screen |
| 10 | 3 s | **Accessories wall** (bags, speakers, keyboards), side angle | Boxes lift off the shelves and swirl |
| 11 | 3.5 s | **Box in hand again** (same setup as shot 6), the ending | Phone rises from the box in pink smoke, then goes back in |

Filming notes to give the user when they're about to shoot:
- Vertical, 30 fps. Record 5–8 s of every shot; film 2 takes of shots 1, 6 and 11.
- Hold still for 1 s at the start and end of each clip. Slow moves only (push-in, slide, tilt).
- Lock focus and brightness (tap and hold on the screen). All store lights on, no people walking through.
- After each clip, take one photo from the same spot: a sharper start image for the AI tool.
- Name files by shot number: 01_raw.mp4 … 11_raw.mp4. If a shot doesn't exist at the store, skip it; don't substitute something else.

## Ask only for what's missing (one short message, or skip if already clear)
1. **Branding**: whose handle or watermark goes on it, or none. Keep brands separate: never put a personal handle on company work, or company branding on personal content.
2. **Music**: optional track, and the second where its drop starts. The reference uses an upbeat track around 100 BPM.

## Plan mode
1. Look at each raw clip: `ffmpeg -v error -i CLIP -vf "fps=1,scale=360:-2,tile=4x1" -frames:v 1 CLIP_sheet.jpg`, then Read the sheet.
2. Match each clip to shots 1–11 by what it shows. Reply with a table: shot # | your clip | ready / missing / redo (and why: shaky, too short, people in frame, cropped).
3. For every matched shot, give its prompt from the list below, filled in with the store name, phone model and colour visible in the clip. Tell the user: make each AI clip 9:16, 5 s (10 s for shot 1 if the tool allows), same framing and camera move as the raw clip; start image = a still or photo of that raw shot. Save as 01_edit.mp4 … 11_edit.mp4.
4. End every prompt with: "Keep [the store name / phone] exactly as in the image: same model, colour, logo and text. No new text."

Prompts:
1. Start image (image edit of the store-front photo): "Same building and camera angle, but as an unfinished bare concrete shell with scaffolding: no signs, no glass, no carpet, same daylight." Video (start = edited image, end = the real photo): "Construction time-lapse of a shop front: concrete blocks and steel beams fly in and lock into place, blue wireframe lines trace the glass front, the [store name] sign scans in as a glowing hologram and becomes real, then a red carpet rolls down the steps. Static camera, daylight, realistic."
2. "Slow push-in towards the [store name] sign; the 3D letters light up with a soft white glow and a light sweep passes across them."
3. No AI: colour-grade the raw clip (brighter, more contrast, richer colour) and use it as 03_edit.mp4.
4. "The [phone model] on the poster turns transparent like an X-ray; its parts (board, batteries, cameras, screws) float out of the poster with bright light streaks, then snap back. Camera still. Keep the poster text unchanged."
5. "The TV switches on with a bright blue energy burst from the centre of the screen; cyan light beams sweep across the room as the camera slowly pulls back."
6. "A [colour] [phone model] rises out of the opened box in the hand, then splits into its parts in mid-air (back glass, cameras, battery, board) with glowing holographic rings and electric arcs, then reassembles. The phone matches the box exactly."
7. "The phones lift out of their boxes on the shelf and orbit in a slow floating ring in the middle of the store, with soft shadows."
8. "Phone cases peel off the wall pegs one after another and fly towards the camera with motion blur."
9. "The MacBook on the table lifts slightly, opens and closes by itself; its screen shows a glowing audio-waveform animation. The poster and other devices stay still."
10. "The boxes on the shelves (speakers, keyboards, cases) lift off and swirl through the air towards the camera, then settle."
11. "A phone-shaped mirror portal appears in the hand, reflecting the store; then the [colour] [phone model] rises from the box in pink-purple smoke and sparkles, and slides back into the box, which glows with blue light streaks."

Before building, check every AI clip frame by frame: wrong phone model or colour (the reference reel showed an older iPhone rising from a new box; avoid that), garbled sign text, extra fingers, melting shapes. Regenerate any clip that has them.

## Build mode
1. Pair clips by shot number: 01_raw with 01_edit, and so on. Leave out a shot only if it's missing.
2. Once per session: `pip install --break-system-packages -q librosa` (for beat snapping). ffmpeg, numpy and Pillow are already installed. iPhone HDR clips are tone-mapped to SDR automatically. Convert HEIC photos to JPG first.
3. Save the script below as `rawedit_reel.py` in a scratch folder. Pass `--durations` with the "On screen" seconds from the table for the shots present, in order. With all 11 shots:
   ```bash
   python3 rawedit_reel.py --raw 01_raw.mp4 02_raw.mp4 ... 11_raw.mp4 --edit 01_edit.mp4 02_edit.mp4 ... 11_edit.mp4 \
     --durations 7.5,3,1,3,3,3,3.5,2.5,4,3,3.5 --music song.mp3 --music-start 12 \
     --handle "@handle" --name "Name" --watermark "AB" -o /mnt/user-data/outputs/raw_vs_edit.mp4
   ```
   Cuts snap to the nearest beat, so each length shifts slightly; a clip shorter than its planned time just plays shorter.
4. QA every time: Read the `_preview.jpg` it prints. Check that each pair shows the same shot on both sides, nothing important is cropped by the 9:16 fill, labels and branding are right, and the JSON shows about −14 LUFS, true peak ≤ −1 and no unhandled `warnings`. Fix and rebuild if needed.
5. Deliver the MP4 (outputs folder + SendUserFile, and the user's connected folder if there is one). Say in one line what was made: length, number of shots, whether the cuts are on the beat.

## House style (built into the script)
- 1080×1920, 30 fps, H.264 + AAC 48 kHz, loudness −14 LUFS, true peak ≤ −1 dBTP.
- White background, black heavy condensed labels (Anton), RAW on the left and AFTER EDIT on the right, same font size.
- Both panels 9:16. The edit panel is 13% bigger than the raw one and sits higher; both are centred on one line. The side margins and empty bottom area keep everything clear of Instagram's buttons and caption.
- Optional: watermark text on the edit panel, a profile pill (handle, name, avatar) under the panels, a call-to-action line.
- The RAW side stays truly raw: no darkening, vignette, blur or glitch.
- No black or empty frames at the end, so the reel loops cleanly.

| Option | Default | Use |
|---|---|---|
| `--raw`, `--edit` | required | Clips or photos in shot order; `clip.mp4@2.5` starts that clip at 2.5 s |
| `--durations` | none | Seconds per shot, e.g. `7.5,3,1,3,3,3,3.5,2.5,4,3,3.5` |
| `--music`, `--music-start` | none, 0 | Song, and where to start it (the drop) |
| `--clip-audio 0.3` | 0 | Mix the AI clips' own sound under the music |
| `--max-seg` | 5 (one pair: full) | Seconds per pair when `--durations` isn't given |
| `--no-beat-snap` | off | Keep exact lengths |
| `--label-left`, `--label-right` | RAW, AFTER EDIT | Change only if the user asks |
| `--handle`, `--name`, `--avatar` | none | Profile pill under the panels |
| `--watermark` | none | Short text on the edit panel |
| `--cta` | none | e.g. "DM 'EDIT' for yours" |
| `--bg`, `--fg` | #FFFFFF, #000000 | Background and label colour |
| `--ratio` | 1.13 | 1 = equal panels |
| `--font` | Anton (downloaded once and cached; DejaVu Sans Condensed Bold if offline) | Any .ttf |

```python
#!/usr/bin/env python3
"""Build a 1080x1920 'RAW vs AFTER EDIT' split-screen reel from paired clips.

Pairs are matched in order: --raw r1 r2 ... --edit e1 e2 ...  (append @SEC to a path to start
that clip at SEC seconds, e.g. shop.mp4@2.5). Needs ffmpeg/ffprobe + Pillow; librosa (optional)
snaps cuts to the music's beats.
"""
import argparse, json, os, subprocess, sys, tempfile, urllib.request
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
ANTON_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/anton/Anton-Regular.ttf"
CACHE = os.path.expanduser("~/.cache/rawedit-reel")
HEAD_FALLBACKS = ["/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
UI_BOLD = ["/usr/share/fonts/opentype/inter/Inter-Bold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
UI_REG = ["/usr/share/fonts/opentype/inter/Inter-Regular.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
SERIF_BOLD = ["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("Command failed:\n" + " ".join(cmd) + "\n" + r.stderr[-3000:])
    return r


def first(paths):
    return next((p for p in paths if p and os.path.exists(p)), None)


def font(paths, size):
    p = first(paths)
    return ImageFont.truetype(p, size) if p else ImageFont.load_default(size)


def heading_font(user_font):
    if user_font:
        return user_font
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, "Anton-Regular.ttf")
    if not (os.path.exists(p) and os.path.getsize(p) > 10000):
        try:
            urllib.request.urlretrieve(ANTON_URL, p)
        except Exception as e:  # offline or blocked: fall back to a local condensed bold
            print(f"[font] Anton download failed ({e}); using fallback", file=sys.stderr)
    if os.path.exists(p) and os.path.getsize(p) > 10000:
        return p
    return first(HEAD_FALLBACKS)


def probe(spec):
    path, start = spec, 0.0
    if "@" in spec:
        head, tail = spec.rsplit("@", 1)
        try:
            path, start = head, float(tail)
        except ValueError:
            pass
    if not os.path.exists(path):
        sys.exit(f"Missing file: {path}")
    d = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]).stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    if v is None:
        sys.exit(f"No video stream in {path}")
    fmt = d["format"].get("format_name", "")
    still = "image2" in fmt or fmt.endswith("_pipe")  # a photo (jpg/png/webp): held on screen for 3 s
    dur = 3.0 if still else float(d["format"].get("duration") or v.get("duration") or 0) - start
    return {"path": path, "start": 0.0 if still else start, "dur": max(dur, 0.1), "still": still,
            "audio": any(s["codec_type"] == "audio" for s in d["streams"]),
            "trc": v.get("color_transfer", ""), "prim": v.get("color_primaries", ""), "mat": v.get("color_space", "")}


def layout(ratio):
    margin, gap = 64, 24
    wl = int((W - 2 * margin - gap) / (1 + ratio)) // 2 * 2
    wr = int(wl * ratio) // 2 * 2
    hl, hr = int(wl * 16 / 9) // 2 * 2, int(wr * 16 / 9) // 2 * 2
    cy = int(H * 0.47)  # both panels centred on the same line, a bit above middle (clear of caption)
    return {"wl": wl, "hl": hl, "xl": margin, "yl": cy - hl // 2,
            "wr": wr, "hr": hr, "xr": W - margin - wr, "yr": cy - hr // 2}


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def make_template(a, lay, head_path, out):
    img = Image.new("RGB", (W, H), hex_rgb(a.bg))
    d = ImageDraw.Draw(img)
    # one font size for both labels: cap height ~20% of the edit panel width, shrunk if a label is too wide
    size = 200
    while size > 20:
        f = ImageFont.truetype(head_path, size) if head_path else ImageFont.load_default(size)
        cap = f.getbbox("H")[3] - f.getbbox("H")[1]
        wide = max(d.textlength(a.label_left, font=f) / lay["wl"], d.textlength(a.label_right, font=f) / lay["wr"])
        if cap <= 0.20 * lay["wr"] and wide <= 0.94:
            break
        size -= 2
    fg = hex_rgb(a.fg)
    d.text((lay["xl"] + lay["wl"] / 2, lay["yl"] - 26), a.label_left, font=f, fill=fg, anchor="ms")
    d.text((lay["xr"] + lay["wr"] / 2, lay["yr"] - 26), a.label_right, font=f, fill=fg, anchor="ms")
    if a.handle or a.name:
        pill_h, pad, av = 92, 12, 68
        top = max(lay["yl"] + lay["hl"], lay["yr"] + lay["hr"]) + 44
        f1, f2 = font(UI_BOLD, 30), font(UI_REG, 25)
        line1, line2 = a.handle or a.name, a.name if a.handle else ""
        tw = max(d.textlength(line1, font=f1), d.textlength(line2, font=f2) if line2 else 0)
        pw = int(pad + av + 18 + tw + 34)
        x0 = (W - pw) // 2
        d.rounded_rectangle([x0, top, x0 + pw, top + pill_h], radius=pill_h // 2, fill=(60, 64, 64))
        ax, ay = x0 + pad, top + (pill_h - av) // 2
        if a.avatar and os.path.exists(a.avatar):
            ph = Image.open(a.avatar).convert("RGB")
            s = min(ph.size)
            ph = ph.crop(((ph.width - s) // 2, (ph.height - s) // 2, (ph.width + s) // 2, (ph.height + s) // 2)).resize((av, av))
            mask = Image.new("L", (av, av), 0)
            ImageDraw.Draw(mask).ellipse([0, 0, av - 1, av - 1], fill=255)
            img.paste(ph, (ax, ay), mask)
        else:
            d.ellipse([ax, ay, ax + av, ay + av], fill=(107, 112, 112))
            initial = (line1.lstrip("@") or "?")[0].upper()
            d.text((ax + av / 2, ay + av / 2), initial, font=font(UI_BOLD, 32), fill="white", anchor="mm")
        tx = ax + av + 18
        if line2:
            d.text((tx, top + 42), line1, font=f1, fill="white", anchor="ls")
            d.text((tx, top + 54), line2, font=f2, fill=(184, 188, 188), anchor="lt")
        else:
            d.text((tx, top + pill_h / 2), line1, font=f1, fill="white", anchor="lm")
    if a.cta:  # optional call to action under the panels/pill, kept above Instagram's caption area
        y = max(lay["yl"] + lay["hl"], lay["yr"] + lay["hr"]) + (44 + 92 + 40 if (a.handle or a.name) else 50)
        d.text((W / 2, y), a.cta, font=font(UI_BOLD, 34), fill=fg, anchor="mt")
    img.save(out)


def make_watermark(text, lay, out):
    w, h = lay["wr"], lay["hr"]
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if text:
        f = font(SERIF_BOLD, int(w * 0.085))
        pos = (w / 2, h * 0.86)
        shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).text((pos[0] + 2, pos[1] + 2), text, font=f, fill=(0, 0, 0, 140), anchor="mm")
        layer = Image.alpha_composite(layer, shadow.filter(ImageFilter.GaussianBlur(3)))
        ImageDraw.Draw(layer).text(pos, text, font=f, fill=(255, 255, 255, 225), anchor="mm")
    layer.save(out)


def beat_times(music, start, need, tmp):
    try:
        import librosa
    except ImportError:
        print("[beats] librosa not installed -> cuts not beat-snapped (pip install librosa)", file=sys.stderr)
        return []
    wav = os.path.join(tmp, "music_beats.wav")  # decode with ffmpeg so any format (mp3/m4a/mp4) works
    run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-ss", f"{start}", "-t", f"{need + 15}", "-i", music,
         "-vn", "-ac", "1", "-ar", "22050", wav])
    y, sr = librosa.load(wav, sr=22050, mono=True)
    _, bt = librosa.beat.beat_track(y=y, sr=sr, units="time")
    return [float(b) for b in bt]


def plan_durations(edits, wants, beats):
    t, out = 0.0, []
    for e, want in zip(edits, wants):
        target = min(e["dur"], want)
        lo = min(1.0, 0.8 * target)  # allow quick ~1 s shots
        end = t + target
        cands = [b for b in beats if lo <= b - t <= e["dur"]]
        if cands:
            end = min(cands, key=lambda b: abs(b - (t + target)))
        out.append(round(end - t, 3))
        t = end
    return out


def vchain(c, w, h, fps):
    pre = ""
    if c["trc"] in ("arib-std-b67", "smpte2084"):  # HDR (e.g. iPhone HLG / Dolby Vision) -> SDR
        pre = (f"zscale=tin={c['trc']}:pin={c['prim'] or 'bt2020'}:min={c['mat'] or 'bt2020nc'}:t=linear:npl=100,"
               "format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,")
    return pre + f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps={fps},format=yuv420p"


def source(c, L, fps):
    if c["still"]:  # loop a photo so the filters get a real stream of frames (a lone frame is dropped by fps)
        return ["-loop", "1", "-framerate", str(fps), "-t", f"{L}", "-i", c["path"]]
    return ["-ss", f"{c['start']}", "-i", c["path"]]


def render_segment(i, raw, edit, L, lay, tpl, wm, tmp, fps):
    out = os.path.join(tmp, f"seg{i:02d}.mp4")
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-loop", "1", "-framerate", str(fps), "-t", f"{L}", "-i", tpl,
           *source(raw, L, fps),
           *source(edit, L, fps),
           "-loop", "1", "-framerate", str(fps), "-t", f"{L}", "-i", wm,
           "-f", "lavfi", "-t", f"{L}", "-i", "anullsrc=r=48000:cl=stereo"]
    hold = f"tpad=stop_mode=clone:stop_duration={L},trim=duration={L},setpts=PTS-STARTPTS"
    fc = (f"[1:v]{vchain(raw, lay['wl'], lay['hl'], fps)},{hold}[r];"
          f"[2:v]{vchain(edit, lay['wr'], lay['hr'], fps)},{hold}[e];"
          f"[0:v]format=yuv420p[bg];[bg][r]overlay={lay['xl']}:{lay['yl']}[t1];"
          f"[t1][e]overlay={lay['xr']}:{lay['yr']}[t2];"
          f"[t2][3:v]overlay={lay['xr']}:{lay['yr']},format=yuv420p,trim=duration={L}[v]")
    if edit["audio"]:
        fc += f";[2:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=duration={L},asetpts=PTS-STARTPTS[a]"
    amap = "[a]" if edit["audio"] else "4:a"
    run(cmd + ["-filter_complex", fc, "-map", "[v]", "-map", amap, "-c:v", "libx264", "-preset", "medium",
               "-crf", "18", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(fps),
               "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{L}", out])
    return out


def loudness(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    tail = r[r.rfind("Summary:"):]
    get = lambda key: next((ln.split(":")[1].split()[0] for ln in tail.splitlines() if ln.strip().startswith(key)), "?")
    return {"integrated_lufs": get("I:"), "true_peak_dbtp": get("Peak:")}


def normalize(src, dst, lufs):
    # aim TP at -1.5 so the final AAC encode still lands at or below -1 dBTP
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(r[r.rfind("{"):r.rfind("}") + 1])
    if "inf" in m["input_i"] or float(m["input_i"]) < -60:  # silent track: nothing to normalise
        run(["ffmpeg", "-y", "-v", "error", "-i", src, "-c", "copy", "-movflags", "+faststart", dst])
        return
    af = (f"loudnorm=I={lufs}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-map", "0:v", "-map", "0:a", "-c:v", "copy", "-af", af,
         "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", dst])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--raw", nargs="+", required=True)
    p.add_argument("--edit", nargs="+", required=True)
    p.add_argument("-o", "--out", required=True)
    p.add_argument("--music"); p.add_argument("--music-start", type=float, default=0.0)
    p.add_argument("--clip-audio", type=float, default=0.0, help="mix edit-clip audio under the music at this volume (0-1)")
    p.add_argument("--max-seg", type=float, help="max seconds per pair (default 5 when several pairs, full length for one)")
    p.add_argument("--durations", help="seconds per pair, comma-separated, e.g. 7.5,3,1,3 (overrides --max-seg)")
    p.add_argument("--no-beat-snap", action="store_true")
    p.add_argument("--label-left", default="RAW"); p.add_argument("--label-right", default="AFTER EDIT")
    p.add_argument("--handle", default=""); p.add_argument("--name", default=""); p.add_argument("--avatar")
    p.add_argument("--watermark", default=""); p.add_argument("--cta", default="", help="e.g. \"DM 'EDIT' for yours\"")
    p.add_argument("--bg", default="#FFFFFF"); p.add_argument("--fg", default="#000000")
    p.add_argument("--font"); p.add_argument("--ratio", type=float, default=1.13, help="edit panel size vs raw (1 = equal)")
    p.add_argument("--fps", type=int, default=30); p.add_argument("--lufs", type=float, default=-14.0)
    a = p.parse_args()
    if len(a.raw) != len(a.edit):
        sys.exit(f"Need the same number of raw ({len(a.raw)}) and edit ({len(a.edit)}) clips")
    raws, edits = [probe(x) for x in a.raw], [probe(x) for x in a.edit]
    max_seg = a.max_seg if a.max_seg else (None if len(edits) == 1 else 5.0)
    targets = [float(x) for x in a.durations.split(",")] if a.durations else None
    if targets and len(targets) != len(edits):
        sys.exit(f"--durations has {len(targets)} values but there are {len(edits)} pairs")
    wants = targets or [e["dur"] if max_seg is None else max_seg for e in edits]
    lay = layout(a.ratio)
    tmp = tempfile.mkdtemp(prefix="rawedit_")
    head = heading_font(a.font)
    tpl, wm = os.path.join(tmp, "template.png"), os.path.join(tmp, "watermark.png")
    make_template(a, lay, head, tpl)
    make_watermark(a.watermark, lay, wm)
    rough = sum(min(e["dur"], w) for e, w in zip(edits, wants))
    beats = [] if (a.no_beat_snap or not a.music) else beat_times(a.music, a.music_start, rough, tmp)
    durs = plan_durations(edits, wants, beats)
    segs = [render_segment(i, r, e, L, lay, tpl, wm, tmp, a.fps) for i, (r, e, L) in enumerate(zip(raws, edits, durs))]
    with open(os.path.join(tmp, "list.txt"), "w") as f:
        f.writelines(f"file '{s}'\n" for s in segs)
    joined = os.path.join(tmp, "joined.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "list.txt"), "-c", "copy", joined])
    total = round(sum(durs), 3)
    mixed = joined
    if a.music:
        mixed = os.path.join(tmp, "mixed.mp4")
        fade = f"afade=t=out:st={max(0.0, total - 0.4):.3f}:d=0.4"
        if a.clip_audio > 0:
            fc = f"[0:a]volume={a.clip_audio}[c];[1:a]{fade}[m];[c][m]amix=inputs=2:duration=first:normalize=0[a]"
        else:
            fc = f"[1:a]{fade},atrim=duration={total}[a]"
        run(["ffmpeg", "-y", "-v", "error", "-i", joined, "-stream_loop", "-1", "-ss", f"{a.music_start}", "-i", a.music,
             "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
             "-ar", "48000", "-t", f"{total}", mixed])
    normalize(mixed, a.out, a.lufs)
    sheet = os.path.splitext(a.out)[0] + "_preview.jpg"
    run(["ffmpeg", "-y", "-v", "error", "-i", a.out, "-vf", f"fps={8 / total:.4f},scale=270:-1,tile=4x2:padding=6:color=gray",
         "-frames:v", "1", sheet])
    cuts, t = [], 0.0
    for L in durs[:-1]:
        t += L
        cuts.append(round(t, 2))
    warn = [f"pair {i + 1}: raw clip is {L - r['dur']:.1f}s shorter than the edit, so it holds its last frame"
            for i, (r, L) in enumerate(zip(raws, durs)) if L - r["dur"] > 0.5 and not r["still"]]
    warn += [f"pair {i + 1}: edit clip is only {e['dur']:.1f}s, shorter than the planned {w:g}s"
             for i, (e, w) in enumerate(zip(edits, wants)) if targets and e["dur"] < w - 0.3]
    if not a.music and not any(e["audio"] for e in edits):
        warn.append("no music and the edit clips are silent: the reel has a silent track (add --music)")
    print(json.dumps({"output": a.out, "preview": sheet, "duration_s": total, "pairs": len(durs), "warnings": warn,
                      "segment_s": durs, "cuts_at_s": cuts, "beat_snapped": bool(beats),
                      "hdr_tonemapped": [c["path"] for c in raws + edits if c["trc"] in ("arib-std-b67", "smpte2084")],
                      "heading_font": os.path.basename(head or "default"), "layout": lay,
                      "loudness": loudness(a.out)}, indent=2))


if __name__ == "__main__":
    main()
```