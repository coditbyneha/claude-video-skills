---
name: "step-photos-reel"
description: "Turn step-by-step photos (recipe, DIY or any process) into a 9:16 RAW vs AFTER EDIT reel with a purple terminal look: natural edit, step labels, hook and outro."
---

# Step photos -> RAW vs AFTER EDIT reel

The user uploads only photos, one per step, with the finished result last. This skill turns them into a post-ready 1080x1920 reel with this look:

- Purple gradient background, terminal header `reel ~ $ git diff raw after-edit` with a blinking cursor.
- Two window panels side by side: **RAW** (smaller, left, `raw.jpg`) shows the photo untouched; **AFTER EDIT** (bigger, higher, glowing, `after-edit.jpg`) shows the same photo with a natural edit. Both move with the same slow camera move.
- A short step label pops in on the AFTER EDIT panel (THE MASALAS, CHOP, TADKA...). The last photo gets "READY!" with the dish name under it.
- It opens on the finished result (hook, no label) and ends on the outro: the person's name plus a terminal typing `follow @theirhandle` and, if they want one, a line such as `comment "RECIPE"`.
- Footer under the panels: the person's name and tagline.

Typical: 5-9 photos make a 25-40 s reel.

## 1. Check the photos
- HEIC photos: `pip install --break-system-packages pillow-heif` once; the script then reads them directly.
- Save the script at the bottom as `stepreel.py` in a scratch folder (never in the user's folder).
- Make a numbered contact sheet of the 9:16 crops and Read it:
  `python3 stepreel.py --photos p1.jpg p2.jpg ... --sheet sheet.jpg`
- From the sheet: confirm the order (the finished result must be last; if the file names don't show the order, sort by what the photos show and say so), spot blurry or duplicate shots, and check the crop. A landscape photo only shows its centre strip: shift it with `photo.jpg@0.3` (left) or `@0.7` (right); `@0.5,0.3` moves it up.

## 2. Labels and branding (ask only for what's missing, in one short message)
- One label per step photo, 1-3 words, plain English, no emoji (e.g. GRATE THE CARROTS, MILK, SLOW COOK, GHEE & SUGAR, DRY FRUITS). If the user gave none, write them from what each photo shows and go ahead; don't stop to ask.
- The title for the last shot (e.g. "Gajar ka Halwa" gives READY! / GAJAR KA HALWA).
- Branding: ask once, in one short message, for the name and the @handle to show. Pass them as `--brand "Name" --handle @handle`, with an optional `--tagline`, `--user` (the short name in the terminal header) and `--cta RECIPE --cta-note "I'll DM you the full recipe"`. If the person wants no name on the reel, leave them all out: the reel then has no footer and no outro. Never use anyone else's name.

## 3. Build
```bash
python3 stepreel.py --photos 01.jpg 02.jpg 03.jpg 04.jpg 05.jpg 06.jpg 07.jpg \
  --labels "grate the carrots" "milk" "slow cook" "ghee & sugar" "dry fruits" "garnish" \
  --title "Gajar ka Halwa" -o /mnt/user-data/outputs/gajar_halwa_raw_vs_edit.mp4
```
Give one label fewer than photos and the last becomes READY! + title. It renders in well under a minute.

## 4. QA, then deliver
- Read the `_preview.jpg` it prints; pull a full-size still for anything unclear (`ffmpeg -ss T -i out.mp4 -frames:v 1 still.png`).
- Check: right order, labels readable and spelled right, nothing important cropped, AFTER EDIT looks better but still real.
- Deliver with SendUserFile (and into the user's connected folder if there is one). Say in one line: length and number of steps. It's silent by default: tell the person to add a sound in Instagram (or rebuild with `--music song.mp3 --music-start SEC`).
- If asked for a caption, write a new one for this reel; never reuse an earlier caption.

## Natural, human-edited look (keep it this way)
- RAW stays truly untouched.
- AFTER EDIT is a believable phone-editor edit: balanced white, a bit of warmth, lifted exposure, gentle contrast, vibrance, light clarity, soft vignette. No HDR halos, no heavy saturation, no AI effects. Use `--grade 0.7` for photos that already look good, `1.2` for dull or dark ones.
- Slow eased camera moves that change from shot to shot, hard cuts, slightly uneven shot lengths like a hand edit (`--even` turns that off).
- No made-up text or claims on screen.

## Options
| Option | Default | Use |
|---|---|---|
| `--photos` | required | Step photos in order, finished result last; `photo.jpg@0.3` shifts the crop |
| `--labels` | STEP 1, STEP 2... | One per step (or one fewer: last = READY!) |
| `--title` | none | Name shown under READY! |
| `--hook`, `--no-hook` | last photo | Photo for the opening shot, or no hook |
| `--sheet out.jpg` | off | Only make the numbered contact sheet |
| `--step-sec`, `--final-sec`, `--hook-sec`, `--end-sec` | 3.4, 4.2, 2.4, 3.7 | Shot lengths in seconds |
| `--grade` | 1.0 | AFTER EDIT strength (0-1.5) |
| `--user`, `--cmd` | reel, git diff raw after-edit | Terminal header |
| `--label-left`, `--label-right` | RAW, AFTER EDIT | Panel headings |
| `--raw-name`, `--edit-name` | raw.jpg, after-edit.jpg | Window titles |
| `--brand`, `--tagline` | none | Name and line in the footer and outro |
| `--handle`, `--cta`, `--cta-note` | none | Outro terminal lines; with no name and no handle there is no outro |
| `--music`, `--music-start` | none | Optional song (normalised to -14 LUFS, fades out) |
| `--even` | off | Exact shot lengths |
| `-o` | /mnt/user-data/outputs/step_reel.mp4 | Output path |

Fonts: JetBrains Mono is fetched once with `npm pack @fontsource/jetbrains-mono` into ~/.cache/stepreel (DejaVu Sans Mono if that fails). Needs ffmpeg, OpenCV, numpy and Pillow (all preinstalled).

```python
#!/usr/bin/env python3
"""Step-by-step photos -> 9:16 'RAW vs AFTER EDIT' reel with a purple terminal look.

Every photo plays twice side by side: untouched on the left (RAW) and naturally graded on the
right (AFTER EDIT), with a slow camera move, a step label and hard cuts like a hand edit.
The final photo opens the reel as a hook and closes it as "READY! <TITLE>", then the outro.
Needs ffmpeg, OpenCV (cv2), numpy and Pillow. Photo focus: photo.jpg@0.3 (x) or @0.3,0.6 (x,y).
"""
import argparse, glob, json, os, shutil, subprocess, sys, tempfile
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H, FPS = 1080, 1920, 30
CACHE = os.path.expanduser("~/.cache/stepreel")
FALLBACK = {400: "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
            700: "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
            800: "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"}
GREEN, WHITE, LAV = (120, 214, 188), (242, 236, 255), (183, 156, 255)
PURPLE, DIM, BARC, GLOW = (170, 118, 255), (150, 132, 200), (22, 16, 36), (140, 80, 255)
# window layout: RAW small on the left, AFTER EDIT bigger and higher
RAW = dict(x=66, y=466, w=430, bar=36, bw=2, border=(96, 74, 140))
EDT = dict(x=528, y=416, w=488, bar=40, bw=3, border=(196, 160, 255))
for P in (RAW, EDT):
    P["iw"] = P["w"] - 2 * P["bw"]
    P["ih"] = int(round(P["iw"] * 16 / 9))
    P["h"] = P["bar"] + P["ih"] + P["bw"]
    P["ix"], P["iy"] = P["x"] + P["bw"], P["y"] + P["bar"]
K = 1.12  # photos are prepared 12% larger than the panel so the camera can move without upscaling
_fonts, _fc = {}, {}


def get_fonts():
    os.makedirs(CACHE, exist_ok=True)
    want = {w: os.path.join(CACHE, f"jbm{w}.woff") for w in (400, 700, 800)}
    if not all(os.path.exists(p) for p in want.values()):
        try:  # JetBrains Mono from npm (works where GitHub/Google Fonts are blocked)
            tmp = tempfile.mkdtemp()
            subprocess.run(["npm", "pack", "@fontsource/jetbrains-mono", "--silent"], cwd=tmp, check=True,
                           capture_output=True, timeout=180)
            subprocess.run(["tar", "xzf", glob.glob(os.path.join(tmp, "*.tgz"))[0], "-C", tmp], check=True)
            for w, p in want.items():
                shutil.copy(os.path.join(tmp, "package", "files", f"jetbrains-mono-latin-{w}-normal.woff"), p)
        except Exception as e:
            print(f"[font] JetBrains Mono unavailable ({e}); using DejaVu Sans Mono", file=sys.stderr)
    _fonts.update({w: (p if os.path.exists(p) else FALLBACK[w]) for w, p in want.items()})


def F(weight, size):
    k = (weight, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(_fonts[weight], size)
    return _fc[k]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("Command failed:\n" + " ".join(cmd) + "\n" + r.stderr[-3000:])
    return r


# ---------------- photos ----------------
def load_photo(spec):
    path, fx, fy = spec, 0.5, 0.5
    if "@" in spec:
        head, tail = spec.rsplit("@", 1)
        try:
            vals = [float(v) for v in tail.split(",")]
            path, fx, fy = head, vals[0], (vals[1] if len(vals) > 1 else 0.5)
        except ValueError:
            pass
    if not os.path.exists(path):
        sys.exit(f"Missing photo: {path}")
    if path.lower().endswith((".heic", ".heif")):
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
        except ImportError:
            sys.exit("HEIC photo: run  pip install --break-system-packages pillow-heif  and retry")
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    w, h = im.size
    tw = min(w, h * 9 / 16); th = tw * 16 / 9          # cover-crop to 9:16 around the focus point
    x0, y0 = (w - tw) * min(max(fx, 0), 1), (h - th) * min(max(fy, 0), 1)
    im = im.crop((round(x0), round(y0), round(x0 + tw), round(y0 + th)))
    return np.asarray(im), {"path": path, "landscape": w > h, "size": [w, h]}


def grade(img, strength=1.0):
    """Natural 'after edit': half white-balance + a touch of warmth, partial auto-levels, gentle S-curve,
    vibrance (boosts dull colours more than strong ones), light clarity and a soft vignette."""
    small = cv2.resize(img, (72, 128), interpolation=cv2.INTER_AREA).reshape(-1, 3).astype(np.float32)
    means = small.mean(0)
    gains = np.clip((means.mean() / np.maximum(means, 1)) ** 0.5, 0.88, 1.15) * np.array([1.03, 1.0, 0.965])
    lum = (small * gains) @ np.array([0.299, 0.587, 0.114])
    lo, hi = np.percentile(lum, 0.7), np.percentile(lum, 99.3)
    x = np.arange(256, dtype=np.float32)
    lut = np.zeros((1, 256, 3), np.uint8)
    for c in range(3):
        v = np.clip(x * gains[c], 0, 255)
        v = 0.6 * np.clip((v - lo) / max(hi - lo, 40.0) * 255, 0, 255) + 0.4 * v
        v = v / 255.0
        v = v - 0.30 * np.sin(2 * np.pi * v) / (2 * np.pi)       # S-curve
        v = np.clip(v, 0, 1) ** 0.96                               # tiny midtone lift
        lut[0, :, c] = np.clip(v * 255 + 0.5, 0, 255).astype(np.uint8)
    out = cv2.LUT(img, lut)
    hsv = cv2.cvtColor(out, cv2.COLOR_RGB2HSV)
    s = np.arange(256, dtype=np.float32)
    slut = np.clip(s * (1 + 0.28 * (1 - s / 255)), 0, 255).astype(np.uint8)
    hsv[..., 1] = cv2.LUT(hsv[..., 1], slut)
    out = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
    blur = cv2.GaussianBlur(out, (0, 0), 2.2)
    out = cv2.addWeighted(out, 1.4, blur, -0.4, 0)
    h, w = out.shape[:2]
    yy, xx = np.mgrid[0:64, 0:36].astype(np.float32)
    r = np.sqrt(((xx - 17.5) / 18) ** 2 + ((yy - 31.5) / 32) ** 2)
    vig = (255 * (1 - 0.16 * np.clip(r - 0.45, 0, 1) ** 1.4)).astype(np.uint8)
    vig = cv2.resize(vig, (w, h), interpolation=cv2.INTER_CUBIC)
    out = cv2.multiply(out, cv2.merge([vig, vig, vig]), scale=1 / 255)
    if strength < 0.999:
        out = cv2.addWeighted(img, 1 - strength, out, strength, 0)
    return out


def prepare(arr, P, edit, strength):
    base = cv2.resize(arr, (int(P["iw"] * K), int(P["ih"] * K)), interpolation=cv2.INTER_AREA)
    return grade(base, strength) if edit else base


def camera(t, kind):
    """Slow eased camera move. Returns (view zoom 1..K, centre x, centre y) in base-relative units."""
    e = t * t * (3 - 2 * t)
    if kind == "hook":
        return 1.0 + 0.10 * e, 0.5, 0.5
    k = kind % 4
    if k == 0:
        return 1.0 + 0.07 * e, 0.5, 0.5                   # push in
    if k == 1:
        return 1.08 - 0.06 * e, 0.5, 0.5                  # pull out
    if k == 2:
        return 1.08, 0.47 + 0.06 * e, 0.5                 # slide right
    return 1.02 + 0.06 * e, 0.5, 0.53 - 0.05 * e          # push in, drift up


def shoot(base, P, z, cx, cy):
    bh, bw = base.shape[:2]
    rw, rh = bw / z, bh / z
    x0 = min(max(cx * bw - rw / 2, 0), bw - rw)
    y0 = min(max(cy * bh - rh / 2, 0), bh - rh)
    s = P["iw"] / rw
    M = np.float32([[s, 0, -s * x0], [0, s, -s * y0]])
    return cv2.warpAffine(base, M, (P["iw"], P["ih"]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


# ---------------- drawing ----------------
def background():
    h, w = H // 8, W // 8
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.clip(np.sqrt(((xx - w / 2) / (w * 0.8)) ** 2 + ((yy - h * 0.40) / (h * 0.55)) ** 2), 0, 1)
    c = (1 - d) ** 1.5
    edge, mid = np.array([30, 14, 56], np.float32), np.array([64, 30, 112], np.float32)
    img = edge + (mid - edge) * c[..., None]
    img *= (1 - 0.38 * np.clip((yy - h * 0.62) / (h * 0.38), 0, 1))[..., None]
    return cv2.resize(img.astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC)


def add_glow(img, box, radius, strength, color=GLOW, blur=26):
    q = 4
    m = np.zeros((H // q, W // q), np.uint8)
    x0, y0, x1, y1 = [v // q for v in box]
    cv2.rectangle(m, (x0, y0), (x1, y1), 255, -1)
    m = cv2.GaussianBlur(m, (0, 0), blur / q)
    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) * (strength / 255)
    out = img.astype(np.float32) + m[..., None] * np.array(color, np.float32)
    return np.clip(out, 0, 255).astype(np.uint8)


def glow_text(pil, xy, text, font, fill, glow=GLOW, radius=14, power=1.0, anchor="mm"):
    layer = Image.new("L", pil.size, 0)
    ImageDraw.Draw(layer).text(xy, text, font=font, fill=255, anchor=anchor)
    bb = layer.getbbox()
    if bb:
        pad = radius * 3
        box = (max(bb[0] - pad, 0), max(bb[1] - pad, 0), min(bb[2] + pad, pil.width), min(bb[3] + pad, pil.height))
        crop = layer.crop(box).filter(ImageFilter.GaussianBlur(radius)).point(lambda v: min(255, int(v * 1.7 * power)))
        g = Image.new("RGB", crop.size, glow)
        pil.paste(g, box[:2], crop)
    ImageDraw.Draw(pil).text(xy, text, font=font, fill=fill, anchor=anchor)


def draw_window(d, P, title):
    x, y, w, h = P["x"], P["y"], P["w"], P["h"]
    d.rounded_rectangle([x, y, x + w - 1, y + h - 1], 14, fill=BARC, outline=P["border"], width=P["bw"])
    for i, col in enumerate([(255, 95, 87), (255, 189, 46), (39, 201, 63)]):
        cx, cy = x + 18 + i * 18, y + P["bar"] // 2
        d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=col)
    d.text((x + w / 2, y + P["bar"] / 2), title, font=F(400, 19), fill=(205, 196, 230), anchor="mm")


def header(d, y, user, cmd, size=30):
    f = F(400, size)
    prompt = f"{user} ~ $ "
    x = (W - f.getlength(prompt + cmd)) / 2
    d.text((x, y), prompt, font=f, fill=GREEN, anchor="lm")
    d.text((x + f.getlength(prompt), y), cmd, font=f, fill=WHITE, anchor="lm")
    return int(x + f.getlength(prompt + cmd) + 4)          # where the blinking cursor goes


def corner_masks(P, r=12):
    m = np.zeros((r, r), np.uint8)
    cv2.circle(m, (0, 0), r - 1, 255, -1, lineType=cv2.LINE_AA)   # quarter disc, centre at top-left
    bl = m[:, ::-1].astype(np.float32)[..., None] / 255             # bottom-left corner patch
    br = m.astype(np.float32)[..., None] / 255                      # bottom-right corner patch
    return r, bl, br


def label_sprite(text, maxw):
    lines = [s.strip() for s in text.upper().split("|") if s.strip()]
    sizes = [52 if len(lines) > 1 else 44] + [30] * (len(lines) - 1)
    while True:
        fonts = [F(800, s) for s in sizes]
        widths = [f.getlength(t) for f, t in zip(fonts, lines)]
        if max(widths) <= maxw or sizes[0] <= 22:
            break
        sizes = [max(16, s - 2) for s in sizes]
    pad, gap = 24, 8
    heights = [f.getbbox("Hg")[3] for f in fonts]
    sw, sh = int(max(widths)) + 2 * pad, sum(heights) + gap * (len(lines) - 1) + 2 * pad
    a = Image.new("L", (sw, sh), 0)
    d = ImageDraw.Draw(a)
    y = pad
    for f, t, hgt in zip(fonts, lines, heights):
        d.text((sw / 2, y), t, font=f, fill=255, anchor="mt")
        y += hgt + gap
    shadow = a.filter(ImageFilter.GaussianBlur(7)).point(lambda v: min(255, int(v * 1.6)))
    sh_arr = np.zeros((sh, sw), np.float32)
    sh_arr[2:, :] = np.asarray(shadow, np.float32)[:-2, :]
    txt = np.asarray(a, np.float32) / 255
    alpha = np.clip(txt + (sh_arr / 255) * 0.75 * (1 - txt), 0, 1)
    rgb = np.where(alpha[..., None] > 0, (txt / np.maximum(alpha, 1e-6))[..., None] * np.array([250, 248, 255], np.float32), 0)
    return np.dstack([rgb, alpha * 255]).astype(np.float32)


def blend(frame, spr, cx, cy, a=1.0, s=1.0):
    if a <= 0.01:
        return
    if abs(s - 1) > 1e-3:
        spr = cv2.resize(spr, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
    h, w = spr.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    reg = frame[y0:y0 + h, x0:x0 + w].astype(np.float32)
    al = spr[..., 3:4] / 255 * a
    frame[y0:y0 + h, x0:x0 + w] = (reg * (1 - al) + spr[..., :3] * al).astype(np.uint8)


def step_template(a):
    img = background()
    img = add_glow(img, (EDT["x"], EDT["y"], EDT["x"] + EDT["w"], EDT["y"] + EDT["h"]), 0, 0.95)
    img = add_glow(img, (RAW["x"], RAW["y"], RAW["x"] + RAW["w"], RAW["y"] + RAW["h"]), 0, 0.22, blur=18)
    pil = Image.fromarray(img)
    d = ImageDraw.Draw(pil)
    cur_x = header(d, 254, a.user, a.cmd)
    d.text((RAW["x"] + RAW["w"] / 2, RAW["y"] - 32), a.label_left, font=F(800, 54), fill=LAV, anchor="ms")
    glow_text(pil, (EDT["x"] + EDT["w"] / 2, EDT["y"] - 32), a.label_right, F(800, 58), WHITE, radius=12,
              power=0.8, anchor="ms")
    d = ImageDraw.Draw(pil)
    draw_window(d, RAW, a.raw_name)
    draw_window(d, EDT, a.edit_name)
    foot = max(RAW["y"] + RAW["h"], EDT["y"] + EDT["h"])
    if a.brand:
        glow_text(pil, (W / 2, foot + 72), a.brand, F(800, 56), (236, 226, 255), radius=14, power=0.9)
    if a.tagline:
        ImageDraw.Draw(pil).text((W / 2, foot + 126), a.tagline, font=F(400, 25), fill=DIM, anchor="mm")
    return np.asarray(pil).copy(), cur_x


def end_template(a):
    img = add_glow(background(), (300, 680, 780, 790), 0, 0.9, blur=60)
    pil = Image.fromarray(img)
    glow_text(pil, (W / 2, 736), a.brand or a.handle, F(800, 92), (238, 230, 255), radius=22, power=1.1)
    tx, ty, tw, th = 80, 880, 920, 368
    d = ImageDraw.Draw(pil)
    d.rounded_rectangle([tx, ty, tx + tw - 1, ty + th - 1], 16, fill=(15, 10, 26), outline=(150, 112, 220), width=2)
    for i, col in enumerate([(255, 95, 87), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([tx + 16 + i * 20, ty + 17, tx + 28 + i * 20, ty + 29], fill=col)
    d.text((tx + tw / 2, ty + 23), f"{a.user} · ~/reels", font=F(400, 20), fill=DIM, anchor="mm")
    d.line([(tx + 2, ty + 46), (tx + tw - 3, ty + 46)], fill=(52, 38, 84), width=2)
    return np.asarray(pil).copy(), (tx, ty, tw, th)


def end_frames(a, n):
    tpl, (tx, ty, tw, th) = end_template(a)
    prompt = f"{a.user} ~ $ "
    lines = [(prompt, f"follow {a.handle}", 1)] if a.handle else []
    if a.cta:
        lines.append((prompt, f'comment "{a.cta}"', 1))
        if a.cta_note:
            lines.append(("", f"# {a.cta_note}", 2))
    lines.append((prompt, "", 1))
    sched, t = [], 6
    for pre, txt, speed in lines:
        sched.append(t)
        t += max(1, len(txt) // speed) + 6
    f = F(400, 40)
    region = (tx + 4, ty + 50, tx + tw - 4, ty + th - 4)
    base = Image.fromarray(tpl[region[1]:region[3], region[0]:region[2]])
    for k in range(n):
        frame = tpl.copy()
        im = base.copy()
        d = ImageDraw.Draw(im)
        y, cursor = 50, None
        for (pre, txt, speed), start in zip(lines, sched):
            if k < start:
                break
            shown = txt[:min(len(txt), (k - start + 1) * speed)]
            x = 32
            if pre:
                d.text((x, y), pre, font=f, fill=GREEN, anchor="lm"); x += f.getlength(pre)
                d.text((x, y), shown, font=f, fill=WHITE, anchor="lm"); x += f.getlength(shown)
            else:
                d.text((x, y), shown, font=f, fill=PURPLE, anchor="lm"); x += f.getlength(shown)
            cursor = (x, y)
            y += 70
        if cursor and (k // 15) % 2 == 0:
            d.rectangle([cursor[0] + 6, cursor[1] - 20, cursor[0] + 28, cursor[1] + 20], fill=PURPLE)
        frame[region[1]:region[3], region[0]:region[2]] = np.asarray(im)
        yield frame


# ---------------- audio ----------------
def normalize(src, dst, lufs=-14.0):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    try:
        m = json.loads(r[r.rfind("{"):r.rfind("}") + 1])
        silent = "inf" in m["input_i"] or float(m["input_i"]) < -60
    except Exception:
        silent = True
    if silent:
        run(["ffmpeg", "-y", "-v", "error", "-i", src, "-c", "copy", "-movflags", "+faststart", dst])
        return
    af = (f"loudnorm=I={lufs}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-map", "0:v", "-map", "0:a", "-c:v", "copy", "-af", af,
         "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", dst])


# ---------------- main ----------------
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--photos", nargs="+", required=True, help="step photos in order; the LAST one is the finished result")
    p.add_argument("--labels", nargs="*", default=[], help="one per step photo; give one fewer and the last becomes READY! TITLE")
    p.add_argument("--title", default="", help="dish / project name, e.g. 'Gajar ka Halwa'")
    p.add_argument("--hook", default="", help="photo for the opening shot (default: the last photo)")
    p.add_argument("--no-hook", action="store_true")
    p.add_argument("-o", "--out", default="/mnt/user-data/outputs/step_reel.mp4")
    p.add_argument("--sheet", help="only write a numbered contact sheet of the photos to this .jpg and stop")
    p.add_argument("--user", default="reel"); p.add_argument("--cmd", default="git diff raw after-edit")
    p.add_argument("--label-left", default="RAW"); p.add_argument("--label-right", default="AFTER EDIT")
    p.add_argument("--raw-name", default="raw.jpg"); p.add_argument("--edit-name", default="after-edit.jpg")
    p.add_argument("--brand", default=""); p.add_argument("--tagline", default="")
    p.add_argument("--handle", default=""); p.add_argument("--cta", default="")
    p.add_argument("--cta-note", default="")
    p.add_argument("--step-sec", type=float, default=3.4); p.add_argument("--final-sec", type=float, default=4.2)
    p.add_argument("--hook-sec", type=float, default=2.4); p.add_argument("--end-sec", type=float, default=3.7)
    p.add_argument("--even", action="store_true", help="exact step lengths (default varies them slightly like a hand edit)")
    p.add_argument("--grade", type=float, default=1.0, help="after-edit strength 0-1.5")
    p.add_argument("--music"); p.add_argument("--music-start", type=float, default=0.0)
    a = p.parse_args()
    if not (a.brand or a.handle):  # nobody to name: skip the outro
        a.end_sec = 0

    get_fonts()
    n = len(a.photos)
    loaded = [load_photo(s) for s in a.photos]
    if a.sheet:  # numbered contact sheet of the 9:16 crops, to check order and framing before building
        tw, th, g = 216, 384, 10
        cols = min(5, n); rows = (n + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (tw + g) + g, rows * (th + g) + g), (24, 14, 40))
        d = ImageDraw.Draw(sheet)
        for i, (arr, _) in enumerate(loaded):
            x, y = g + (i % cols) * (tw + g), g + (i // cols) * (th + g)
            sheet.paste(Image.fromarray(arr).resize((tw, th)), (x, y))
            d.rounded_rectangle([x + 6, y + 6, x + 52, y + 40], 8, fill=(138, 77, 255))
            d.text((x + 29, y + 23), str(i + 1), font=F(800, 22), fill="white", anchor="mm")
        sheet.save(a.sheet, quality=88)
        print(json.dumps({"sheet": a.sheet, "photos": [m["path"] for _, m in loaded],
                          "landscape": [i + 1 for i, (_, m) in enumerate(loaded) if m["landscape"]]}))
        return
    labels = list(a.labels)
    if not labels:
        labels = [f"STEP {i + 1}" for i in range(n - 1)]
    if len(labels) == n - 1:
        labels.append(f"READY!|{a.title}" if a.title else "READY!")
    if len(labels) != n:
        sys.exit(f"{n} photos but {len(a.labels)} labels: give {n} (or {n - 1} and let the last be READY!)")
    hook_arr = None
    if not a.no_hook:
        hook_arr = load_photo(a.hook)[0] if a.hook else loaded[-1][0]
    jitter = [0.0, 0.2, -0.1, 0.15, -0.2, 0.1, -0.05] if not a.even else [0.0]
    shots = []
    if hook_arr is not None:
        shots.append(dict(arr=hook_arr, label=None, dur=a.hook_sec, move="hook"))
    for i, ((arr, _), lab) in enumerate(zip(loaded, labels)):
        dur = a.final_sec if i == n - 1 else a.step_sec + jitter[i % len(jitter)]
        shots.append(dict(arr=arr, label=lab, dur=dur, move=i))

    tpl, cur_x = step_template(a)
    r, bl, br = corner_masks(EDT)
    maxw = EDT["iw"] - 36
    total_frames = sum(int(round(s["dur"] * FPS)) for s in shots) + int(round(a.end_sec * FPS))
    tmp = tempfile.mkdtemp(prefix="stepreel_")
    silent_mp4 = os.path.join(tmp, "video.mp4")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-profile:v", "high", silent_mp4], stdin=subprocess.PIPE)
    k_global = 0
    for s in shots:
        raw_b = prepare(s["arr"], RAW, False, a.grade)
        edt_b = prepare(s["arr"], EDT, True, a.grade)
        spr = label_sprite(s["label"], maxw) if s["label"] else None
        nf = int(round(s["dur"] * FPS))
        for k in range(nf):
            fr = tpl.copy()
            z, cx, cy = camera(k / max(nf - 1, 1), s["move"])
            for P, base in ((RAW, raw_b), (EDT, edt_b)):
                img = shoot(base, P, z, cx, cy)
                x, y, iw, ih = P["ix"], P["iy"], P["iw"], P["ih"]
                under = fr[y + ih - r:y + ih, x:x + r].astype(np.float32), fr[y + ih - r:y + ih, x + iw - r:x + iw].astype(np.float32)
                fr[y:y + ih, x:x + iw] = img
                for (cx0, m, und) in ((x, bl, under[0]), (x + iw - r, br, under[1])):
                    patch = fr[y + ih - r:y + ih, cx0:cx0 + r].astype(np.float32)
                    fr[y + ih - r:y + ih, cx0:cx0 + r] = (patch * m + und * (1 - m)).astype(np.uint8)
            if spr is not None:
                t = min(1.0, k / 5.0)
                e = 1 - (1 - t) ** 3
                blend(fr, spr, EDT["ix"] + EDT["iw"] / 2, EDT["iy"] + 70 + spr.shape[0] / 2 - 24, a=e, s=0.9 + 0.1 * e)
            if ((k_global // 15) % 2) == 0:
                cv2.rectangle(fr, (cur_x + 2, 254 - 17), (cur_x + 19, 254 + 16), PURPLE, -1)
            enc.stdin.write(fr.tobytes())
            k_global += 1
    if a.end_sec > 0:
        for fr in end_frames(a, int(round(a.end_sec * FPS))):
            enc.stdin.write(fr.tobytes())
    enc.stdin.close(); enc.wait()
    total = total_frames / FPS

    mixed = os.path.join(tmp, "mixed.mp4")
    if a.music:
        fc = f"[1:a]afade=t=out:st={max(0.0, total - 0.6):.3f}:d=0.6,atrim=duration={total:.3f}[a]"
        run(["ffmpeg", "-y", "-v", "error", "-i", silent_mp4, "-stream_loop", "-1", "-ss", f"{a.music_start}", "-i", a.music,
             "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
             "-ar", "48000", "-t", f"{total:.3f}", mixed])
    else:
        run(["ffmpeg", "-y", "-v", "error", "-i", silent_mp4, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
             "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-t", f"{total:.3f}", mixed])
    normalize(mixed, a.out)
    sheet = os.path.splitext(a.out)[0] + "_preview.jpg"
    run(["ffmpeg", "-y", "-v", "error", "-i", a.out, "-vf", f"fps={8 / total:.4f},scale=270:-1,tile=4x2:padding=6:color=gray",
         "-frames:v", "1", sheet])
    warn = [f"photo {i + 1} is landscape: only its centre strip shows in the 9:16 panels (check the preview; "
            f"shift it with {m['path']}@0.3 or @0.7)" for i, (_, m) in enumerate(loaded) if m["landscape"]]
    if not a.music:
        warn.append("silent track: add a trending sound in Instagram (or pass --music song.mp3 --music-start SEC)")
    print(json.dumps({"output": a.out, "preview": sheet, "duration_s": round(total, 2), "shots": len(shots),
                      "labels": labels, "fonts": os.path.basename(_fonts[800]), "warnings": warn}, indent=2))


if __name__ == "__main__":
    main()
```