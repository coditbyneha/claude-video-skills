#!/usr/bin/env python3
"""Beat-synced reel renderer (1080x1920, 30 fps). Needs work/audio.json + work/seg.wav from analyze_audio.py.
  python3 render.py plan.json --preview          one frame per shot (+ the drop) -> out/preview.jpg
  python3 render.py plan.json --frames 30,344    chosen output frames -> out/preview.jpg
  python3 render.py plan.json                    full render -> out/<title>.mp4 (+ out/<title>_no_text.mp4 when the plan has text)
Plan format: references/plan-format.md"""
import bisect, json, math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FPS, W, H, SW, SH, QW, QH, BH = 30, 1080, 1920, 1296, 2304, 270, 480, 760
PL = json.load(open(sys.argv[1])); A = json.load(open(PL.get('audio', 'work/audio.json')))
OUT = PL.get('out_dir', 'out'); os.makedirs(OUT, exist_ok=True); TITLE = PL.get('title', 'Reel')
N = int(round(A['duration'] * FPS)); DUR = N / FPS; G = A['grid']; PER = A['period']
DROP, DI, GAP = A.get('drop'), A.get('drop_index'), A.get('gap')
BUILD, OUTRO = A.get('build_start', 0.), A.get('outro_start', DUR - 1.5)
KT, ST, KP = np.array(A['kicks']), np.array(A['snares']), A['kick_env']
HOT0 = DROP if DROP is not None else BUILD
CALM_END = GAP[0] if GAP else HOT0

def bt(b):
    i = max(0, min(int(math.floor(b)), len(G) - 1)); nxt = G[i + 1] if i + 1 < len(G) else G[i] + PER
    return min(DUR, G[i] + (b - i) * (nxt - G[i]))
def phase(t):
    i = bisect.bisect_right(G, t + 1e-6) - 1
    if i < 0: return 0.
    nxt = G[i + 1] if i + 1 < len(G) else G[i] + PER
    return min(1., (t - G[i]) / (nxt - G[i]))
def since(ev, t):
    j = np.searchsorted(ev, t + 1e-6) - 1
    return t - ev[j] if j >= 0 else None
def ease(u): return .5 - .5 * math.cos(math.pi * min(1, max(0, u)))
def eout(u): u = min(1, max(0, u)); return 1 - (1 - u) ** 3

# ---------- clips
def probe(f):
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'format=duration:stream=width,height,r_frame_rate:stream_side_data=rotation', '-of', 'json', f]))
    st = j['streams'][0]; w, h = st['width'], st['height']
    rot = next((int(sd.get('rotation', 0) or 0) for sd in st.get('side_data_list', []) or [] if 'rotation' in sd), 0)
    if abs(rot) % 180 == 90: w, h = h, w
    n, d = st['r_frame_rate'].split('/'); return w, h, float(n) / float(d), float(j['format']['duration'])
CL = PL['clips']; INFO = {k: probe(v) for k, v in CL.items()}
def vf_for(k, cx=.5, cy=.5):
    w, h = INFO[k][:2]
    if w / h > 9 / 16 + .01:
        cw = int(h * 9 / 16) // 2 * 2; crop = f'crop={cw}:{h}:{int(max(0, min(w - cw, cx * w - cw / 2)))}:0,'
    elif w / h < 9 / 16 - .01:
        ch = int(w * 16 / 9) // 2 * 2; crop = f'crop={w}:{ch}:0:{int(max(0, min(h - ch, cy * h - ch / 2)))},'
    else: crop = ''
    return crop + f'scale={SW}:{SH}:flags=bicubic'

# ---------- shots on the beat grid
SHOTS, b = [], 0.
for i, s in enumerate(PL['shots']):
    s = dict(s, i=i, b0=b, o0=bt(b)); nb = s.get('beats', 'rest')
    if nb == 'rest' or i == len(PL['shots']) - 1: s['o1'] = DUR
    else: b += float(nb); s['o1'] = bt(b)
    if s['o1'] - s['o0'] > .5 / FPS: SHOTS.append(s)
    else: print(f'WARNING shot {i} dropped: the reel is already over (beats add up to more than the song window)')
TRANS = {'zoom', 'spin', 'whipH', 'whipV', 'glitch', 'leak'}
TR = {s['o0']: s.get('in', 'cut') for s in SHOTS[1:] if s.get('in', 'cut') != 'match'}
CUTS = sorted(TR); LEAKPK = {s['o0']: (.55 if 'split' in s else .95) for s in SHOTS}
HITS, FLARES, SWEEPS = [], [], []
if DROP is not None:
    HITS.append((DROP, 1.0, 20, 40, .35, 1.25)); FLARES.append((DROP, 1.0)); SWEEPS.append(DROP + .15)
    j = DI + 4
    while j < len(G) and G[j] < OUTRO - 1e-6:
        if (j - DI) % 8 == 0: HITS.append((G[j], .35, 12, 22, .12, 1)); FLARES.append((G[j], .6))
        else: HITS.append((G[j], .3, 6, 10, .06, 1))
        j += 4
    if SHOTS[-1]['o0'] > DROP: SWEEPS.append(SHOTS[-1]['o0'] + .1)

def speed_at(t, s):
    v = s.get('velocity')
    if v and t >= HOT0 - .5 / FPS:
        return s.get('outro_speed', .55) if t >= OUTRO else v[0] + (v[1] - v[0]) * phase(t) ** 2
    return float(s.get('speed', 1.))
def src_times(s):
    f0, f1 = int(round(s['o0'] * FPS)), int(round(s['o1'] * FPS)); ts, x = [], float(s.get('src', 0.))
    for fi in range(f0, f1): ts.append(x); x += speed_at(fi / FPS, s) / FPS
    return f0, ts

# ---------- text (each word pops on its beat)
def font_path():
    for p in (PL.get('font'), '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        if p and os.path.exists(p): return p
    try: return subprocess.check_output(['fc-match', '-f', '%{file}', 'sans:bold']).decode().strip() or None
    except Exception: return None
FONT = font_path()
def F(px): return ImageFont.truetype(FONT, px) if FONT else ImageFont.load_default(px)
COLS = {'accent': tuple(PL.get('accent', [80, 235, 130])), 'white': (245, 245, 245)}
SIZES = {'big': (150, .04), 'small': (62, .18)}
def tw(t, f, tr): return sum(f.getlength(c) for c in t) + tr * (len(t) - 1)
def word_layers(lines, cy):
    spec = []
    for t, sz, col in lines:
        px, tr = SIZES[sz] if isinstance(sz, str) else (int(sz), .06); f = F(px)
        while tw(t, f, tr * px) > 860 and px > 20: px -= 4; f = F(px)
        spec.append((t, f, px, COLS.get(col, COLS['white']) if isinstance(col, str) else tuple(col), tr * px))
    hs = [sp[2] * 1.12 for sp in spec]; y = cy - sum(hs) / 2; items = []
    for (t, f, px, col, trk), hh in zip(spec, hs):
        x = (W - tw(t, f, trk)) / 2
        for wd in t.split(' '): items.append((wd, x, y, f, col, trk)); x += tw(wd, f, trk) + 2 * trk + f.getlength(' ')
        y += hh
    out = []
    for wd, x, y, f, col, trk in items:
        def draw(d, dy, fill, stroke, sf):
            xx = x
            for ch in wd: d.text((xx, y + dy), ch, font=f, fill=fill, stroke_width=stroke, stroke_fill=sf); xx += f.getlength(ch) + trk
        sh = Image.new('L', (W, H), 0); draw(ImageDraw.Draw(sh), 8, 255, 7, 255)
        sh = sh.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * .8))
        lay = Image.composite(Image.new('RGBA', (W, H), (0, 0, 0, 255)), Image.new('RGBA', (W, H), (0, 0, 0, 0)), sh)
        d = ImageDraw.Draw(lay); draw(d, 0, (0, 0, 0, 255), 4, (0, 0, 0, 255)); draw(d, 0, col + (255,), 0, None)
        a = np.array(lay); ys, xs = np.where(a[:, :, 3] > 0); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        r = a[y0:y1, x0:x1]; out.append((int(x0), int(y0), r[:, :, 2::-1].astype(np.float32), r[:, :, 3:4].astype(np.float32) / 255))
    return out
TEXT = []
for g in PL.get('text', []):
    lays = word_layers(g['lines'], g.get('y', .365) * H); wa = list(g['words_at'])
    wa += [wa[-1]] * (len(lays) - len(wa)); ts = [bt(x) for x in wa[:len(lays)]]
    TEXT.append((ts[0], bt(g['until']), list(zip(ts, lays))))
def add_text(out, t):
    for a, b_, words in TEXT:
        if not a <= t <= b_: continue
        for ta, (x0, y0, bgr, al) in words:
            if t < ta: continue
            k = min(1, (t - ta) / .05, (b_ - t) / .12); sc = 1 + .35 * (1 - eout((t - ta) / .14))
            if sc > 1.001:
                h, w = bgr.shape[:2]; nw, nh = int(w * sc), int(h * sc)
                bgr = cv2.resize(bgr, (nw, nh)); al = cv2.resize(al, (nw, nh))[..., None]
                x0, y0 = int(x0 + (w - nw) / 2), int(y0 + (h - nh) / 2)
            h, w = bgr.shape[:2]; xa, ya = max(0, x0), max(0, y0); xb, yb = min(W, x0 + w), min(H, y0 + h)
            bb, aa = bgr[ya - y0:yb - y0, xa - x0:xb - x0], al[ya - y0:yb - y0, xa - x0:xb - x0] * k
            reg = out[ya:yb, xa:xb].astype(np.float32); out[ya:yb, xa:xb] = (reg * (1 - aa) + bb * aa).astype(np.uint8)
    return out

# ---------- grade, light and transitions
yy, xx = np.mgrid[0:H, 0:W]
rr = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
VIG = (np.dstack([1 - .36 * np.clip((rr - .42) / .58, 0, 1) ** 1.5] * 3) * 255).astype(np.uint8); del yy, xx, rr
xl = np.arange(256) / 255.; LUT = np.clip(255 * (xl - .06 * np.sin(2 * np.pi * xl)), 0, 255).astype(np.uint8)
WHITEF = np.full((H, W, 3), 255, np.uint8)
qy, qx = np.mgrid[0:QH, 0:QW].astype(np.float32)
PAL = {'warm': [(40, 140, 255), (120, 60, 255), (120, 210, 255)], 'green': [(120, 255, 90), (200, 255, 170), (90, 200, 40)],
       'blue': [(255, 160, 60), (255, 220, 150), (200, 120, 40)], 'purple': [(255, 90, 170), (255, 170, 230), (200, 60, 120)],
       'red': [(60, 60, 255), (90, 150, 255), (40, 40, 200)], 'gold': [(80, 200, 255), (150, 230, 255), (40, 160, 230)]}
ACC = PL.get('accent_palette', 'warm')
def screen(a, b): return cv2.add(a, cv2.subtract(b, cv2.multiply(a, b, scale=1 / 255.)))
def leak(t, pal, seed, k):
    rng = np.random.default_rng(seed); acc = np.zeros((QH, QW, 3), np.float32)
    for col in PAL[pal]:
        ph, sp, sg = rng.uniform(0, 6.28), rng.uniform(.4, 1.0), rng.uniform(.3, .55) * QW
        cx = QW * (.5 + .65 * math.sin(sp * t + ph)); cy = QH * (.5 + .6 * math.cos(.7 * sp * t + 1.3 * ph))
        acc += np.exp(-((qx - cx) ** 2 + (qy - cy) ** 2) / (2 * sg * sg))[..., None] * np.float32(col)
    return cv2.resize(np.clip(acc * k, 0, 255).astype(np.uint8), (W, H))
y0f = .42 * QH
FLARE = np.clip((np.exp(-((qy - y0f) ** 2) / 3.4) * np.exp(-((qx - QW / 2) ** 2) / (2 * (QW * .5) ** 2))
                 + np.exp(-((qx - QW / 2) ** 2 + (qy - y0f) ** 2) / 512.) + .35 * np.exp(-((qx - QW / 2) ** 2 + (qy - y0f) ** 2) / 4050.))[..., None]
                * np.float32((255, 245, 210)), 0, 255)
def flare(k): return cv2.resize(np.clip(FLARE * k, 0, 255).astype(np.uint8), (W, H))
def sweep(u, k):
    d = -150 + u * (QW + QH * .6 + 300); band = np.exp(-((qx + qy * .6 - d) ** 2) / 968.) * k * 255
    return cv2.resize(np.dstack([band] * 3).astype(np.uint8), (W, H))
BL = np.clip((np.arange(256) - 195) * (255 / 60.), 0, 255).astype(np.uint8)
def bloom(img, k):
    sm = cv2.GaussianBlur(cv2.LUT(cv2.resize(img, (QW, QH), interpolation=cv2.INTER_AREA), BL), (0, 0), 6)
    return screen(img, cv2.resize(cv2.convertScaleAbs(sm, alpha=k), (W, H)))
def zoom_blur(img, k):
    res = img
    for i, sc in enumerate((1 + .05 * k, 1 + .1 * k, 1 + .15 * k), 2):
        M = np.float32([[sc, 0, W / 2 * (1 - sc)], [0, sc, H / 2 * (1 - sc)]])
        res = cv2.addWeighted(res, (i - 1) / i, cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT101), 1 / i, 0)
    return res
def rot_blur(img, k):
    res = img
    for i, a in enumerate((4 * k, -4 * k), 2):
        res = cv2.addWeighted(res, (i - 1) / i, cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), a, 1.0), (W, H),
                                                               borderMode=cv2.BORDER_REFLECT101), 1 / i, 0)
    return res
def glitch(img, p, seed):
    rng = np.random.default_rng(seed); out = img.copy()
    for _ in range(int(rng.integers(6, 12))):
        a = int(rng.integers(0, H - 20)); h = int(rng.integers(12, 160))
        out[a:a + h] = np.roll(out[a:a + h], int(rng.integers(-110, 110) * p), axis=1)
    return out

def fx(img, t, s, fi):
    o0, o1 = s['o0'], s['o1']; dt = t - o0; z0, z1 = s.get('zoom', [1.0, 1.0]); z = z0 + (z1 - z0) * ease(dt / (o1 - o0))
    fl = rgb = shk = pump = 0.; kpf = KP[min(fi, len(KP) - 1)]
    hot = HOT0 - .5 / FPS <= t < OUTRO; bld = BUILD - 1e-6 <= t < CALM_END and not hot
    if hot or bld:
        dk, ds = since(KT, t), since(ST, t)
        if dk is not None: z += (.06 if hot else .035) * math.exp(-dk / .1)
        if ds is not None: shk = (10 if hot else 6) * math.exp(-ds / .08); rgb = (6 if hot else 0) * math.exp(-ds / .08)
        pump = (.12 if hot else .06) * kpf
    if o0 in TR and o0 >= BUILD - 1e-6: z += .06 * math.exp(-dt / .11); fl = .2 * math.exp(-dt / .05)
    for ht, fa, ra, sa, za, m in HITS:
        if t >= ht - .5 / FPS:
            d = t - ht; fl = max(fl, fa * math.exp(-d / (.08 * m))); rgb = max(rgb, ra * math.exp(-d / (.1 * m)))
            shk = max(shk, sa * math.exp(-d / (.15 * m))); z += za * math.exp(-d / (.14 * m))
    tr = None; ang = wx = wy = 0.
    for c in CUTS:
        u = int(round((t - c) * FPS))
        if -3 <= u <= 2 and TR[c] in TRANS: tr = TR[c]; p = (u + 4) / 4 if u < 0 else (3 - u) / 4; sg = -1 if u < 0 else 1; break
    if tr == 'zoom': z *= 1 + .6 * p * p
    elif tr == 'spin': ang = -sg * 28 * p * p; z *= 1.15
    elif tr == 'whipH': wx = sg * W * .55 * p * p
    elif tr == 'whipV': wy = sg * H * .45 * p * p
    elif tr == 'glitch': rgb = max(rgb, 18 * p)
    rng = np.random.default_rng(fi); dx, dy = (rng.uniform(-1, 1, 2) * shk) if shk > .5 else (0, 0)
    sc = z * W / SW; hh = H / (2 * sc); cyp = min(max(s.get('fy', .5) * SH, hh), SH - hh)
    th = math.radians(ang); ca, sa = math.cos(th) * sc, math.sin(th) * sc
    M = np.float32([[ca, sa, W / 2 + dx + wx - (ca * SW / 2 + sa * cyp)], [-sa, ca, H / 2 + dy + wy - (-sa * SW / 2 + ca * cyp)]])
    out = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)
    if tr == 'zoom': out = zoom_blur(out, p)
    elif tr == 'spin': out = rot_blur(out, p)
    elif tr == 'whipH': out = cv2.blur(out, (int(120 * p) | 1, 1))
    elif tr == 'whipV': out = cv2.blur(out, (1, int(120 * p) | 1))
    elif tr == 'glitch': out = glitch(out, p, fi)
    if rgb >= 1:
        q = int(rgb); bb, gg, r = cv2.split(out); out = cv2.merge([np.roll(bb, -q, 1), gg, np.roll(r, q, 1)])
    out = cv2.multiply(cv2.LUT(out, LUT), VIG, scale=1 / 255.)
    out = bloom(out, (.22 + .4 * kpf) if hot else .2)
    lk = [(PL.get('ambient_leak', .2), ACC if t < SHOTS[0]['o1'] else 'warm', 3)] if t < BUILD else []
    if DROP is not None and t >= DROP - .5 / FPS: lk.append((math.exp(-(t - DROP) / .35), ACC, 11))
    lk += [(LEAKPK[c] * math.exp(-((t - c) / .12) ** 2), ACC if DROP is not None and c >= DROP else 'warm', int(c * 100))
           for c in CUTS if TR[c] == 'leak']
    k_, pal, sd = max(lk, default=(0, 'warm', 0))
    if k_ > .03: out = screen(out, leak(t, pal, sd, k_))
    fk = max([v * math.exp(-(t - ht) / .28) for ht, v in FLARES if t >= ht - .5 / FPS], default=0)
    if fk > .03: out = screen(out, flare(fk))
    for s0 in SWEEPS:
        if 0 <= (t - s0) / .6 <= 1: out = screen(out, sweep((t - s0) / .6, .45))
    if fl > .01: out = cv2.addWeighted(out, 1 - min(1, fl), WHITEF, min(1, fl), 0)
    a = (1 + pump) * min(1, t / .2, (DUR - t) / 1.0)
    if DROP is not None:
        g0 = GAP[0] if GAP else DROP
        if g0 - 2 * PER <= t < g0 and int((t - (g0 - 2 * PER)) / (PER / 2)) % 2: a *= .8
        if GAP and GAP[0] <= t < DROP: a *= 1 - .55 * ease((t - GAP[0]) / (DROP - GAP[0]))
    if abs(a - 1) > .005: out = cv2.convertScaleAbs(out, alpha=max(0, a))
    return out

# ---------- decoding
def frames(s, ts):
    k = s['clip']; fr = INFO[k][2]; ss = float(s.get('src', 0.)); fs = SW * SH * 3
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{ss:.3f}', '-t', f'{ts[-1] - ss + .4:.3f}', '-i', CL[k], '-an', '-vf',
                          vf_for(k, s.get('cx', .5), s.get('cy', .5)), '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    cur, prev, last = -1, None, None
    for st in ts:
        x = (st - ss) * fr; i0 = int(math.floor(x)); a = x - i0
        while cur < i0 + 1:
            b_ = p.stdout.read(fs)
            if len(b_) < fs: break
            prev, last = last, np.frombuffer(b_, np.uint8).reshape(SH, SW, 3); cur += 1
        if last is None: yield np.zeros((SH, SW, 3), np.uint8)
        elif cur >= i0 + 1 and prev is not None:
            yield cv2.addWeighted(prev, 1 - a, last, a, 0) if .1 < a < .9 else (prev if a <= .1 else last)
        else: yield last
    p.kill(); p.wait()
SLOTS = (0, 772, 1544)
def band_vf(bd): return vf_for(bd['clip'], bd.get('cx', .5), bd.get('cy', .5)) + f",crop={SW}:{BH}:0:{int(bd.get('y', .5) * (SH - BH))}"
def band_times(s): return [bt(s['b0'] + i * s.get('band_beats', 1)) for i in range(len(s['split']))]
def place(cv, im, bi, t, ta):
    k = (t - ta) * FPS; off = 0
    if k < 5: off = int((1 - eout(k / 5)) * SW) * (-1 if bi % 2 == 0 else 1); im = cv2.blur(im, (int(80 * (1 - k / 5)) | 1, 1))
    xa, xb = max(0, off), min(SW, SW + off)
    if xb > xa: cv[SLOTS[bi]:SLOTS[bi] + BH, xa:xb] = im[:, xa - off:xb - off]
def split_frames(s, f0, n):
    bands, tas = s['split'][:3], band_times(s); fs = SW * BH * 3; last = [None] * 3
    procs = [subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f"{float(bd.get('src', 0)):.3f}", '-t', f'{n / FPS + .4:.3f}', '-i', CL[bd['clip']],
                               '-an', '-vf', f'setpts=PTS-STARTPTS,fps={FPS},' + band_vf(bd), '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
                              stdout=subprocess.PIPE) for bd in bands]
    for j in range(n):
        t = (f0 + j) / FPS; cv = np.zeros((SH, SW, 3), np.uint8)
        for bi, ta in enumerate(tas):
            if t < ta - 1e-6: continue
            b_ = procs[bi].stdout.read(fs)
            if len(b_) == fs: last[bi] = np.frombuffer(b_, np.uint8).reshape(BH, SW, 3)
            if last[bi] is not None: place(cv, last[bi], bi, t, ta)
        yield cv
    for p in procs: p.kill(); p.wait()
def grab(k, st, vf, h):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(0, st):.3f}', '-i', CL[k], '-frames:v', '1', '-vf', vf, '-f', 'rawvideo',
                          '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, SW, 3) if len(raw) == h * SW * 3 else np.zeros((h, SW, 3), np.uint8)

# ---------- report, preview, render
for s in SHOTS:
    note = ''
    if 'split' not in s:
        ts = src_times(s)[1]; dur_c = INFO[s['clip']][3]
        if ts[-1] > dur_c - .05: note = f'  WARNING needs {s["clip"]} up to {ts[-1]:.1f}s but it is {dur_c:.1f}s long'
        note = f'  src {ts[0]:.2f}->{ts[-1]:.2f}' + note
    if DROP is not None and s['o0'] - 1e-3 <= DROP < s['o1']: note += '  <- DROP'
    print(f"shot {s['i']:2d} {s.get('clip', 'split'):>5} {s['o0']:6.2f}-{s['o1']:6.2f}s {s.get('in', '')}{note}")
if len(sys.argv) > 2 and sys.argv[2] in ('--preview', '--frames'):
    if sys.argv[2] == '--frames': fis = [int(x) for x in sys.argv[3].split(',')]
    else: fis = sorted({int((s['o0'] + s['o1']) / 2 * FPS) for s in SHOTS} | ({int(round(DROP * FPS)) + 3} if DROP is not None else set()))[:40]
    cells = []
    for fi in fis:
        fi = min(fi, N - 1); t = fi / FPS
        s = next(x for x in SHOTS if int(round(x['o0'] * FPS)) <= fi < int(round(x['o1'] * FPS)))
        if 'split' in s:
            img = np.zeros((SH, SW, 3), np.uint8)
            for bi, (bd, ta) in enumerate(zip(s['split'][:3], band_times(s))):
                if t >= ta - 1e-6: place(img, grab(bd['clip'], float(bd.get('src', 0)) + t - ta, band_vf(bd), BH), bi, t, ta)
        else:
            f0, ts = src_times(s); img = grab(s['clip'], ts[fi - f0], vf_for(s['clip'], s.get('cx', .5), s.get('cy', .5)), SH)
        c = cv2.resize(add_text(fx(img, t, s, fi), t), (135, 240)); cv2.putText(c, f"{fi} s{s['i']}", (3, 232), 0, .45, (0, 255, 255), 1)
        cells.append(c)
    while len(cells) % 8: cells.append(np.zeros_like(cells[0]))
    cv2.imwrite(f'{OUT}/preview.jpg', np.vstack([np.hstack(cells[i:i + 8]) for i in range(0, len(cells), 8)]), [cv2.IMWRITE_JPEG_QUALITY, 82])
    print(f'wrote {OUT}/preview.jpg'); sys.exit()

def enc(name):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                             '-i', A['wav'], '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                             '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', name], stdin=subprocess.PIPE)
names = [f'{OUT}/{TITLE}.mp4'] + ([f'{OUT}/{TITLE}_no_text.mp4'] if TEXT else []); encs = [enc(n) for n in names]
for s in SHOTS:
    f0 = int(round(s['o0'] * FPS)); n = int(round(s['o1'] * FPS)) - f0
    for i, img in enumerate(split_frames(s, f0, n) if 'split' in s else frames(s, src_times(s)[1])):
        t = (f0 + i) / FPS; o = fx(img, t, s, f0 + i)
        if TEXT: encs[1].stdin.write(o.tobytes()); o = add_text(o, t)
        encs[0].stdin.write(o.tobytes())
for e in encs: e.stdin.close(); e.wait()
for n in names:
    r = subprocess.run(['ffmpeg', '-i', n, '-af', 'volumedetect', '-vn', '-f', 'null', '-'], capture_output=True, text=True).stderr
    mv = next((l.split('mean_volume:')[1].strip() for l in r.splitlines() if 'mean_volume' in l), 'unknown')
    print(f'wrote {n}  {DUR:.2f}s  mean volume {mv}' + ('  <- SILENT, do not deliver' if mv.startswith('-9') else ''))
