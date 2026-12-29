#!/usr/bin/env python3
"""event_film.py - turn a folder of raw event videos into
   1) separate edited clips  2) one full film  3) a connected multi-part playlist with thumbnails.

Every command can be stopped and run again; finished work is kept in the work folder
(~/event_film_work, or $EVENT_WORK) and only what changed in plan.json is made again.

  init --src DIR [--out DIR]     list the videos in the order they were shot
  sheets [--every S] [--limit S] contact sheets with clip number and time on every picture
  pauses CLIP FROM TO            quiet moments in a clip, for cuts that do not chop a word
  plan                           check plan.json and print the running order and lengths
  go [--limit S]                 do the next stretch of all remaining work; repeat until ALL DONE
  scan [--limit S]               search the finished film for blur, camera swings and dark dips
  look [NAME] [--every S] [--at 12:20-12:40@0.5 ...]   pictures from the film ("film" or "part1")
  cards                          one sheet with all titles, glimpses, end card and thumbnails
  verify [--limit S]             read the finished files back and check picture, sound and length
"""
import argparse, fcntl, glob, hashlib, json, math, os, queue, re, struct, subprocess, sys, threading, time, wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

cv2.setNumThreads(2)
WORK = os.environ.get('EVENT_WORK') or os.path.join(os.path.expanduser('~'), 'event_film_work')
PC, AU, SC, TMP = (os.path.join(WORK, d) for d in ('pieces', 'sound', 'scout', 'tmp'))
W, H, SR = 1920, 1080, 48000
FL = W * H * 3 // 2                       # bytes in one yuv420p frame
EXT = ('.mp4', '.mov', '.m4v', '.mkv', '.avi', '.3gp', '.webm', '.mts', '.m2ts')
GOLD, WHITE, SOFT, INK = (247, 167, 31), (255, 255, 255), (226, 226, 226), (32, 18, 36)
T0 = time.time()


def die(m): print('PROBLEM: ' + m); sys.exit(2)
def rj(p, d=None): return json.load(open(p)) if os.path.exists(p) else d
def wj(p, o): json.dump(o, open(p + '.tmp', 'w')); os.replace(p + '.tmp', p)
def h8(*a): return hashlib.md5(json.dumps(a, sort_keys=True).encode()).hexdigest()[:8]
def base(n): return int(re.match(r'\d+', str(n))[0])
def pid(n): return '%03d%s' % (base(n), str(n)[len(str(base(n))):])
def mmss(s): return '%d:%02d' % (int(s) // 60, int(s) % 60)
def clean_name(s):
    s = s.replace('&', 'and').replace("'", '').replace('\u2019', '')
    return re.sub(r'\s+', ' ', re.sub(r'[^\w .\-]', ' ', s)).strip(' .') or 'Untitled'
def rm(f):
    try: os.remove(f)
    except OSError: open(f, 'wb').close(); os.replace(f, f + '.old')      # folders where deleting is blocked
def run(a, inp=None): return subprocess.run(a, input=inp, capture_output=True)


def ffver():
    m = re.search(r'version n?(\d+)\.(\d+)', run(['ffmpeg', '-version']).stdout.decode())
    return (int(m[1]), int(m[2])) if m else (9, 0)
PASS = ['-fps_mode', 'passthrough'] if ffver() >= (5, 1) else ['-vsync', '0']


# ------------------------------------------------------------------ videos
def probe(f):
    j = json.loads(run(['ffprobe', '-v', 'error', '-print_format', 'json', '-show_format', '-show_streams', f]).stdout or b'{}')
    v = [s for s in j.get('streams', []) if s['codec_type'] == 'video' and not s.get('disposition', {}).get('attached_pic')]
    if not v: return None
    v = v[0]; rot = float(v.get('tags', {}).get('rotate', 0) or 0)
    for s in v.get('side_data_list', []): rot = float(s.get('rotation', rot))
    w, h = int(v['width']), int(v['height'])
    if round(abs(rot)) % 180 == 90: w, h = h, w
    n, d = (v.get('avg_frame_rate') or '30/1').split('/'); fps = float(n) / float(d) if float(d or 0) else 30.0
    name = os.path.basename(f)
    m = re.search(r'(20\d\d)[-_]?(\d\d)[-_]?(\d\d)[-_ T]?(\d\d)[-_.:]?(\d\d)[-_.:]?(\d\d)', name)
    ct = j['format'].get('tags', {}).get('creation_time') or ''
    return dict(file=f, name=name, dur=float(v.get('duration') or j['format']['duration']), w=w, h=h, fps=round(fps, 2),
                hdr=v.get('color_transfer') if v.get('color_transfer') in ('arib-std-b67', 'smpte2084') else None,
                matrix=v.get('color_space'), audio=any(s['codec_type'] == 'audio' for s in j['streams']),
                t_name=''.join(m.groups()) if m else None, t_meta=re.sub(r'\D', '', ct)[:14] or None,
                t_file=time.strftime('%Y%m%d%H%M%S', time.localtime(os.path.getmtime(f))))


def cmd_init(a):
    src = os.path.abspath(os.path.expanduser(a.src)); out = os.path.abspath(os.path.expanduser(a.out)) if a.out else os.path.join(src, 'Edited')
    fs = [os.path.join(src, f) for f in sorted(os.listdir(src)) if f.lower().endswith(EXT) and not f.startswith('.')]
    if not fs: die('no videos found in ' + src)
    with ThreadPoolExecutor(4) as ex: V = list(ex.map(probe, fs))
    for f, v in zip(fs, V):
        if not v: print('cannot read, left out:', os.path.basename(f))
    V = [v for v in V if v]; how = 't_name' if all(v['t_name'] for v in V) else 't_meta' if all(v['t_meta'] for v in V) else None
    for v in V: v['when'] = v[how] if how else (v['t_name'] or v['t_meta'] or v['t_file'])
    V.sort(key=lambda v: (v['when'], v['name']))
    for i, v in enumerate(V): v['id'] = i + 1
    r25 = sum(abs(v['fps'] - 25) < .3 or abs(v['fps'] - 50) < .3 for v in V)
    for d in (PC, AU, SC, TMP): os.makedirs(d, exist_ok=True)
    wj(os.path.join(WORK, 'job.json'), dict(src=src, out=out, check=os.path.join(src, '_to_delete', 'check'), fps=a.fps or (25 if r25 * 2 > len(V) else 30), clips=V))
    print('%d videos, %.1f minutes, %.1f GB. Output folder: %s' % (len(V), sum(v['dur'] for v in V) / 60, sum(os.path.getsize(v['file']) for v in V) / 1e9, out))
    if not how: print('NOTE: not every video carries its recording time, so check the order below.')
    for v in V:
        w = v['when']; print('%3d  %s:%s:%s  %6.1fs  %dx%d %s%s%s  %s' % (v['id'], w[8:10], w[10:12], w[12:14], v['dur'], v['w'], v['h'], 'tall ' if v['h'] > v['w'] else '', 'HDR ' if v['hdr'] else '', '' if v['audio'] else 'NO SOUND', v['name']))


class Job:
    def __init__(s, need_plan=True):
        j = rj(os.path.join(WORK, 'job.json')) or die('run "init" first')
        s.src, s.out, s.check, s.fps = j['src'], j['out'], j['check'], j['fps']; s.V = {v['id']: v for v in j['clips']}
        s.D = round(.4 * s.fps); s.GOP = 2 * s.fps; s.CH = 8 * s.GOP; s.S = SR // s.fps
        os.makedirs(s.check, exist_ok=True); s.plan = None
        if need_plan: s.read_plan()

    # ---------------------------------------------------------------- plan
    def read_plan(s):
        p = os.path.join(WORK, 'plan.json')
        if not os.path.exists(p): die('no plan yet: write ' + p)
        try: P = json.load(open(p))
        except Exception as e: die('plan.json is not valid JSON: %s' % e)
        s.plan = P; s.title = dict(host='', event='', date='', **{}); s.title.update(P.get('title', {}))
        def secs(L, by=None):
            R = []
            for x in L:
                if isinstance(x, str):
                    m = [q for q in s.film if q[0] == x]
                    if not m: die('part uses section "%s", which is not in "sections"' % x)
                    R.append(m[0])
                else: R.append((x.get('label', ''), [str(n) for n in x['clips']]))
            return R
        s.film = []; s.film = secs(P.get('sections', []))
        s.parts = [dict(x, sections=secs(x['sections'])) for x in P.get('parts', [])]
        ids = [n for _, c in s.film for n in c]; pid = [n for x in s.parts for _, c in x['sections'] for n in c]
        for nm, L in (('sections', ids), ('parts', pid)):
            dup = sorted({n for n in L if L.count(n) > 1}); bad = sorted({n for n in L if not re.fullmatch(r'\d+[a-z]*', n) or base(n) not in s.V})
            if dup: die('%s: clip used twice: %s (to use one video in several places, call the pieces 7a, 7b ... and give each its own cuts)' % (nm, dup))
            if bad: die('%s: no such clip: %s' % (nm, bad))
        s.used = ids + [n for n in pid if n not in ids]
        if not s.used: die('plan.json has no sections')
        cuts, tall = P.get('cuts', {}), P.get('tall', {}); kind = {str(n): k for k in ('speech', 'talk', 'music', 'ambient', 'mute') for n in P.get('sound', {}).get(k, [])}
        by = lambda d, n: d.get(n, d.get(str(base(n))))
        for d, nm in ((cuts, 'cuts'), (tall, 'tall')):
            x = [k for k in d if k not in s.used and k not in {str(base(n)) for n in s.used} and base(k) not in {base(n) for n in P.get('skip', [])}]
            if x: print('note: "%s" has entries for clips that are not used: %s' % (nm, x))
        s.C = {}
        for n in s.used:
            v = s.V[base(n)]
            if not n.isdigit() and n not in cuts: die('clip %s needs its own entry in "cuts"' % n)
            seg = [[float(a), float(b)] for a, b in cuts.get(n, [[min(.2, v['dur'] / 20), max(v['dur'] - .3, v['dur'] * .9)]])]
            for i, (a, b) in enumerate(seg):
                if a < 0 or b > v['dur'] + .05: die('clip %s: cut %.2f-%.2f is outside the clip (%.2f s long)' % (n, a, b, v['dur']))
                if i and a < seg[i - 1][1]: die('clip %s: cuts must be in order and must not overlap' % n)
            N = [round((b - a) * s.fps) for a, b in seg]
            if min(N) < 2 * s.D + 2: die('clip %s: every kept piece must be at least %.1f s' % (n, (2 * s.D + 2) / s.fps + .05))
            o = [0]
            for x in N[:-1]: o.append(o[-1] + x - s.D)
            F = o[-1] + N[-1]; t = None
            if v['h'] > v['w']:
                t = list(by(tall, n) or ['fill']); t = t if len(t) > 1 else t + [dict(crop=.35, fill=.12).get(t[0], 0)]
                if t[0] not in ('crop', 'fill', 'fit'): die('clip %s: "tall" must start with crop, fill or fit' % n)
            c = dict(n=n, v=v, segs=seg, N=N, o=o, F=F, tall=t, kind=(by(kind, n) or 'ambient') if v['audio'] else 'mute')
            b0, b1 = s.D, F - s.D; e = list(range(b0, b1, s.CH)) + [b1]
            if len(e) > 2 and e[-1] - e[-2] < s.GOP: e.pop(-2)
            c['e'] = e; c['colour'] = P.get('colour', 'auto'); c['fix_dark'] = P.get('fix_dark', True) is not False
            c['sig'] = h8(v['file'], seg, t, c['colour'], c['fix_dark'], s.fps); s.C[n] = c
        Hindi = any('\u0900' <= ch <= '\u097f' for ch in json.dumps([s.title, P.get('thanks'), P.get('sections'), P.get('parts')], ensure_ascii=False)); set_hindi(Hindi)
        s.fname = clean_name(' '.join(x for x in (s.title['event'] or 'Event', s.title['date']) if x))

    def grade(s, c):
        q = rj(os.path.join(SC, '%03d.json' % base(c['n']))) or {}
        if c['colour'] != 'auto' or 'p' not in q: return dict(b=0., w=1., g=1., s=1.)
        p1, med, p99 = q['p']; b = float(np.clip((p1 - .035) * .9, 0, .125)); w = float(np.clip(p99 + .035, .94, 1)); m = (med - b) / (w - b)
        g = float(np.clip(np.log(m) / np.log(.46 if m < .46 else min(m, .56)), .94, 1.16)) if 0 < m < 1 else 1.
        return dict(b=b, w=w, g=g, s=1.04 + .9 * b)

    def lift(s, c):
        """gain per frame that evens out auto-exposure dips; None when the clip is steady"""
        if not c['fix_dark'] or c['F'] < 3 * s.fps: return None
        x = np.clip(np.concatenate([np.load(lum(c['n'], i)) for i in range(len(c['e']) - 1)]), .02, .98); tgt = min(.34, .87 * float(np.percentile(x, 65))); K = np.clip(tgt * (1 - x) / (x * (1 - tgt)), 1, 2.3); sg = .6 * s.fps
        r = np.arange(-int(3 * sg), int(3 * sg) + 1); w = np.exp(-r * r / (2 * sg * sg)); w /= w.sum(); K = np.exp(np.convolve(np.pad(np.log(K), len(r) // 2, 'edge'), w, 'valid')).astype(np.float32)
        return K if K.max() > 1.12 else None

    # ---------------------------------------------------------------- reading source frames
    def vf(s, c):
        v = c['v']; g = s.grade(c); w, h = v['w'], v['h']; m = v['matrix']; sd = m in ('smpte170m', 'bt470bg') or (not m and h < 700 and w < 1100)
        col = ':out_range=tv' + (':in_color_matrix=bt601:out_color_matrix=bt709' if sd else ''); fl = 'area' if w >= 1.4 * W or h >= 1.4 * W else 'bicubic'
        pre = 'fps=%d:start_time=0,tpad=stop=-1:stop_mode=clone' % s.fps; tail = 'format=yuv420p'
        if v['hdr']:
            k = min(1, 1920 / w); w, h = round(w * k / 2) * 2, round(h * k / 2) * 2; col = ''; pre += ',scale=%d:%d:flags=bicubic,' % (w, h) + 'zscale=tin=%s:min=bt2020nc:pin=bt2020:rin=tv:t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p' % v['hdr']
        tail += ",lutyuv=y='16+219*pow(clip(((val-16)/219-%.4f)/%.4f,0,1),%.4f)':u='128+(val-128)*%.3f':v='128+(val-128)*%.3f',setsar=1" % (g['b'], g['w'] - g['b'], 1 / g['g'], g['s'], g['s'])
        bed = "scale=240:136:force_original_aspect_ratio=increase:flags=area,crop=240:136,boxblur=7:2,scale=%d:%d:flags=bicubic%s,lutyuv=y='16+(val-16)*0.62',setsar=1" % (W, H, col)
        if not c['tall']:
            if 1.66 <= w / h <= 1.9: return ['-vf', '%s,scale=%d:%d:flags=%s%s,%s' % (pre, W, H, fl, col, tail)]
            return ['-filter_complex', '[0:v]%s,split[a][b];[b]%s[g];[a]scale=%d:%d:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=%s%s,setsar=1[m];[g][m]overlay=(W-w)/2:(H-h)/2,%s' % (pre, bed, W, H, fl, col, tail)]
        mode, y = c['tall']; P = 'scale=1080:1920:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=%s%s,pad=1920:1920:(1080-iw)/2:(1920-ih)/2,setsar=1' % (fl, col)
        if mode == 'crop':
            ch = min(h, round(w * .5625 / 2) * 2); y0 = min(int(y * h), h - ch) // 2 * 2
            L = '[a]crop=%d:%d:0:%d,scale=%d:%d:flags=bicubic%s,setsar=1[L]' % (w, ch, y0, W, H, col); n = 'split[a][b]'
        else:
            ch = min(h, round(w * 1.25 / 2) * 2) if mode == 'fill' else h; y0 = min(int(y * h), h - ch) // 2 * 2 if mode == 'fill' else 0
            L = '[a]crop=%d:%d:0:%d,split[a1][a2];[a2]%s[g];[a1]scale=-2:%d:flags=%s%s,setsar=1[m];[g][m]overlay=(W-w)/2:0,setsar=1[L]' % (w, ch, y0, bed, H, fl, col); n = 'split[a][b]'
        return ['-filter_complex', '[0:v]%s,%s;%s;[b]%s[P];[L][P]vstack,%s' % (pre, n, L, P, tail)]

    def source(s, c, c0, c1):
        """edited frames c0..c1 of a clip, with the soft joins between its kept pieces"""
        hold = {}; S = len(c['segs']); size = FL if not c['tall'] else W * 3000 * 3 // 2
        for k in range(S):
            o, N = c['o'][k], c['N'][k]; l0, l1 = max(c0 - o, 0), min(c1 - o, N)
            if l0 >= l1: continue
            n = l1 - l0; p = subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-ss', '%.4f' % (c['segs'][k][0] + l0 / s.fps), '-t', '%.3f' % (n / s.fps + .5), '-i', c['v']['file'], '-an', '-sn', *s.vf(c), '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'yuv420p', 'pipe:1'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
            big(p.stdout)
            for j in range(l0, l1):
                f = readn(p.stdout, size)
                if f is None: raise RuntimeError('clip %s could not be read: %s' % (c['n'], p.stderr.read().decode()[-300:]))
                q = o + j
                if k > 0 and j < s.D and q in hold: f = mix(hold.pop(q), f, (j + 1) / (s.D + 1))
                if k < S - 1 and j >= N - s.D: hold[q] = f; continue
                yield q, f
            p.stdout.close(); p.stderr.close(); p.wait()


def big(f):
    try: fcntl.fcntl(f.fileno(), 1031, 1 << 20)
    except Exception: pass
def readn(f, n):
    b = np.empty(n, np.uint8); m = memoryview(b); k = 0
    while k < n:
        r = f.readinto(m[k:])
        if not r: return None
        k += r
    return b
def planes(f, h=H, w=W):
    q = h * w // 4; return f[:h * w].reshape(h, w), f[h * w:h * w + q].reshape(h // 2, w // 2), f[h * w + q:h * w + 2 * q].reshape(h // 2, w // 2)
def mix(a, b, t): return cv2.addWeighted(a, 1 - t, b, t, 0).ravel()
def dim(f, k):
    if k >= 1: return f
    n = W * H; k = max(0., k); return np.concatenate([cv2.convertScaleAbs(f[:n], alpha=k, beta=16 * (1 - k)).ravel(), cv2.convertScaleAbs(f[n:], alpha=k, beta=128 * (1 - k)).ravel()])
def ease(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)
def bgr(f): return cv2.cvtColor(f.reshape(H * 3 // 2, W), cv2.COLOR_YUV2BGR_I420)
def yuv(f): return cv2.cvtColor(f, cv2.COLOR_BGR2YUV_I420).ravel()
XN = np.clip((np.arange(256, dtype=np.float32) - 16) / 219, 0, 1)
def relight(f, k, h, w=W):
    if k < 1.02: return f
    r = k / (1 + (k - 1) * XN); yl = np.clip(16 + 219 * XN * r + .5, 0, 255).astype(np.uint8); y = f[:h * w].reshape(h, w); q = h * w // 4
    R = cv2.LUT(cv2.resize(y, (w // 2, h // 2), interpolation=cv2.INTER_AREA), (r ** .7).astype(np.float32)); out = [cv2.LUT(y, yl).ravel()]
    for i in (0, 1):
        c = f[h * w + i * q:h * w + (i + 1) * q].reshape(h // 2, w // 2).astype(np.float32); out.append(cv2.convertScaleAbs(cv2.add(cv2.multiply(cv2.subtract(c, 128.), R), 128.)).ravel())
    return np.concatenate(out)


class Enc:
    """one finished piece; every piece starts on a key frame and has the same format, so pieces join without re-encoding"""
    def __init__(s, path, fps, w=W, h=H):
        s.path, s.tmp, s.n = path, path[:-4] + '.part.mp4', 0
        s.p = subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', '%dx%d' % (w, h), '-framerate', str(fps), '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-preset', 'superfast', '-crf', '20', '-maxrate', '14M', '-bufsize', '28M',
            '-g', str(2 * fps), '-keyint_min', str(2 * fps), '-sc_threshold', '0', '-bf', '2', '-profile:v', 'high', '-level:v', '4.1' if fps <= 30 else '4.2', '-x264-params', 'stitchable=1', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', '-video_track_timescale', str(512 * fps), s.tmp], stdin=subprocess.PIPE, bufsize=0)
        big(s.p.stdin); s.q = queue.Queue(10); s.err = None; s.t = threading.Thread(target=s.run, daemon=True); s.t.start()
    def run(s):
        while True:
            b = s.q.get()
            if b is None: break
            if s.err: continue
            try:
                m = memoryview(b).cast('B'); k = 0
                while k < len(m): k += s.p.stdin.write(m[k:])
            except Exception as e: s.err = e
        s.p.stdin.close()
    def put(s, b): s.q.put(np.ascontiguousarray(b)); s.n += 1
    def close(s):
        s.q.put(None); s.t.join(); r = s.p.wait()
        if r or s.err: raise RuntimeError('encoder failed for %s: %s' % (s.path, s.err))
        os.replace(s.tmp, s.path)


# ------------------------------------------------------------------ look at the footage
def keytimes(f):
    """times of the key frames, read from the file's own index (mp4/mov); None when there is none"""
    try:
        m = moov(f); k = None
        for t, o, h, z in boxes(m, 8):
            tr = m[o:o + z]
            if t == 'trak' and find(tr, ['mdia', 'minf', 'vmhd']): k = tr; break
        g = lambda *x: find(k, list(x)); ts = struct.unpack('>I', g('mdia', 'mdhd')[20:24] if g('mdia', 'mdhd')[8] == 0 else g('mdia', 'mdhd')[28:32])[0]; q = g('mdia', 'minf', 'stbl', 'stts'); r = u32(q, 16, 2 * struct.unpack('>I', q[12:16])[0]).reshape(-1, 2)
        t = np.concatenate([[0], np.cumsum(np.repeat(r[:, 1], r[:, 0]))]) / ts; ss = g('mdia', 'minf', 'stbl', 'stss'); return t[:-1] if ss is None else t[u32(ss, 16, struct.unpack('>I', ss[12:16])[0]) - 1]
    except Exception: return None


def cmd_sheets(a):
    J = Job(False); todo = []; want = {}
    for n, v in J.V.items():
        if os.path.exists(os.path.join(SC, '%03d.json' % n)) and not a.every: continue
        d = v['dur']; step = a.every or (2 if d <= 20 else 3 if d <= 90 else 4 if d <= 600 else 8 if d <= 1800 else 15); k = keytimes(v['file']); L = []
        for t in list(np.arange(0, max(.1, d - .4), step)) + [max(0, d - .5)]:
            q = float(k[np.abs(k - t).argmin()]) if k is not None and len(k) else None
            if q is None or abs(q - t) > 1.3: L.append((round(float(t), 2), False))
            elif not L or L[-1][0] != round(q, 2): L.append((round(q, 2), True))
        want[n] = L; todo += [(n, t, key) for t, key in L if not os.path.exists(pic(n, t))]
    def grab(x):
        n, t, key = x; v = J.V[n]; tw, th = (156, 277) if v['h'] > v['w'] else (260, 146)
        if time.time() - T0 > a.limit: return
        for pre in ([['-noaccurate_seek', '-skip_frame', 'nokey', '-ss', '%.3f' % (t + .005)]] if key else []) + [['-ss', '%.3f' % t], ['-ss', '%.3f' % max(0, t - 1)]]:
            r = run(['ffmpeg', '-nostdin', '-v', 'error', '-threads', '2', *pre, '-i', v['file'], '-an', '-sn', '-frames:v', '1', '-vf', 'scale=%d:%d:flags=area' % (tw, th), '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-']).stdout
            if len(r) >= tw * th * 3: cv2.imwrite(pic(n, t), np.frombuffer(r, np.uint8)[:tw * th * 3].reshape(th, tw, 3), [cv2.IMWRITE_JPEG_QUALITY, 90]); return
        cv2.imwrite(pic(n, t), np.zeros((th, tw, 3), np.uint8))
    with ThreadPoolExecutor(5) as ex: list(ex.map(grab, todo))
    left = sum(not os.path.exists(pic(n, t)) for n, L in want.items() for t, _ in L)
    if left: print('RUN AGAIN: %d of %d pictures still to take' % (left, sum(map(len, want.values())))); return
    for n, L in want.items():
        Y = np.stack([cv2.cvtColor(cv2.imread(pic(n, t)), cv2.COLOR_BGR2GRAY)[::2, ::2] for t, _ in L[::max(1, len(L) // 24)]]); wj(os.path.join(SC, '%03d.json' % n), dict(shown=[t for t, _ in L], p=[float(x) for x in np.percentile(Y, [1, 50, 99]) / 255]))
    for tall, cols, rows, tw, th, nm in ((False, 6, 9, 260, 146, 'sheet'), (True, 10, 4, 156, 277, 'tall')):
        T = []
        for n, v in J.V.items():
            if (v['h'] > v['w']) != tall: continue
            for i, t in enumerate(rj(os.path.join(SC, '%03d.json' % n))['shown']):
                x = cv2.imread(pic(n, t)); l = '%d  %s' % (n, mmss(t)); cv2.rectangle(x, (0, 0), (9 * len(l) + 4, 17), (0, 110, 0) if i == 0 else (0, 0, 0), -1); cv2.putText(x, l, (3, 13), 0, .45, (255, 255, 255) if i == 0 else (0, 255, 255), 1, cv2.LINE_AA); T.append(x)
        save_sheets(J, T, cols, rows, nm)


def save_sheets(J, T, cols, rows, nm):
    out = []
    for k in range(0, len(T), cols * rows):
        t = T[k:k + cols * rows]
        while len(t) % cols: t.append(np.zeros_like(T[0]))
        f = os.path.join(J.check, '%s_%02d.jpg' % (nm, k // (cols * rows) + 1)); cv2.imwrite(f, np.vstack([np.hstack(t[i:i + cols]) for i in range(0, len(t), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 80]); out.append(f)
    for f in out: print(f)


def cmd_pauses(a):
    J = Job(False); v = J.V.get(a.clip) or die('no such clip'); x = np.frombuffer(run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(a.start), '-t', str(a.end - a.start), '-i', v['file'], '-vn', '-ac', '1', '-ar', '16000', '-af', 'highpass=f=200,lowpass=f=4000', '-f', 'f32le', '-']).stdout, np.float32)
    m = len(x) // 800; e = 20 * np.log10(np.sqrt((x[:m * 800].reshape(m, 800) ** 2).mean(1)) + 1e-6); g = np.convolve(e, np.ones(5) / 5, 'same'); typ = float(np.median(e)); R = []
    for i in np.argsort(g[3:-3]) + 3:
        if all(abs(i - j) > 8 for j in R): R.append(int(i))
        if len(R) == 6: break
    print('usual level %.0f dB; best places to cut:' % typ, ', '.join('%.2f s (%.0f dB)' % (a.start + (i + .5) * .05, g[i]) for i in sorted(R)))


# ------------------------------------------------------------------ finished pieces of a clip
def lum(n, i): return os.path.join(PC, '%s_L%03d.npy' % (pid(n), i))
def pic(n, t): return os.path.join(SC, '%03d_%07d.jpg' % (n, round(t * 100)))
def pth(n, k): return os.path.join(PC, '%s_%s.mp4' % (pid(n), k))
def bodies(J, n): e = J.C[n]['e']; return [(pth(n, 'B%03d' % i), e[i], e[i + 1]) for i in range(len(e) - 1)]
def allpieces(J, n): return [(pth(n, 'H'), 0, J.D)] + bodies(J, n) + [(pth(n, 'T'), J.C[n]['F'] - J.D, J.C[n]['F'])]
def tallpieces(J, n): e = J.C[n]['e']; b = [0] + e[1:-1] + [J.C[n]['F']]; return [(pth(n, 'P%03d' % i), b[i], b[i + 1]) for i in range(len(b) - 1)]


def fresh(J):
    """drop pieces of clips whose cuts changed; clear leftovers of an interrupted run"""
    for f in glob.glob(os.path.join(PC, '*.part.mp4')) + glob.glob(os.path.join(TMP, '*.raw')): rm(f)
    old = rj(os.path.join(WORK, 'sig.json'), {})
    for n, c in J.C.items():
        if old.get(n) != c['sig']:
            for f in glob.glob(os.path.join(PC, pid(n) + '_*')): rm(f)
            old[n] = c['sig']
    wj(os.path.join(WORK, 'sig.json'), old)


def render_jobs(J):
    R = []
    for n in J.used:
        c = J.C[n]; e = c['e']; m = len(e) - 1
        for i in range(m):
            out = [pth(n, 'B%03d' % i)] + ([pth(n, 'H')] if i == 0 else []) + ([pth(n, 'T')] if i == m - 1 else []) + ([pth(n, 'P%03d' % i)] if c['tall'] else [])
            R.append((n, i, 0 if i == 0 else e[i], c['F'] if i == m - 1 else e[i + 1], out))
    return R


def render_one(J, j):
    n, i, a, b, out = j; c = J.C[n]; F, D = c['F'], J.D; E = {}; Y = []
    for o in out: k = os.path.basename(o).split('_')[1][0]; E[k] = Enc(o, J.fps) if k != 'P' else Enc(o, J.fps, 1080, 1920)
    for q, f in J.source(c, a, b):
        if c['tall']:
            y, u, v = planes(f, 3000); E['P'].put(np.concatenate([y[1080:, :1080].ravel(), u[540:, :540].ravel(), v[540:, :540].ravel()])); f = np.concatenate([y[:1080].ravel(), u[:540].ravel(), v[:540].ravel()])
        E['H' if q < D else 'T' if q >= F - D else 'B'].put(f); Y.append((float(f[:W * H].reshape(H, W)[::8, ::8].mean()) - 16) / 219)
    np.save(lum(n, i), np.array(Y, np.float32))
    for x in E.values(): x.close()


def even_out(J, n, left, did):
    """second pass over a clip whose brightness dips; returns (finished, did some work)"""
    ok = os.path.join(PC, pid(n) + '_even.ok'); c = J.C[n]
    if os.path.exists(ok): return True, did
    K = J.lift(c)
    for f, a, b in (allpieces(J, n) + (tallpieces(J, n) if c['tall'] else [])) if K is not None else []:
        if os.path.exists(f + '.lit') or K[a:b].max() < 1.02: continue
        if left() < 10 + (b - a) / 9 and did: return False, did
        w, h = (1080, 1920) if os.path.basename(f).split('_')[1][0] == 'P' else (W, H); E = Enc(f, J.fps, w, h)
        for i, x in enumerate(frames(J, [(f, 0, b - a)], 0, b - a, w * h * 3 // 2)): E.put(relight(x, float(K[a + i]), h, w))
        E.close(); open(f + '.lit', 'w').close(); did = True
    open(ok, 'w').close(); return True, did


def frames(J, L, start, cnt, size=FL):
    """decoded yuv frames from a list of (file, first, end) pieces that follow each other"""
    got = 0; last = None
    for f, p0, p1 in L:
        if p1 <= start or got >= cnt: continue
        i = max(0, start - p0); n = min(p1 - p0 - i, cnt - got)
        p = subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-ss', '%.4f' % max(0, (i - .5) / J.fps), '-i', f, '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'], stdout=subprocess.PIPE, bufsize=0); big(p.stdout)
        for _ in range(n):
            x = readn(p.stdout, size)
            if x is None: break
            last = x; got += 1; yield x
        p.stdout.close(); p.wait()
    while got < cnt and last is not None: got += 1; yield last


# ------------------------------------------------------------------ titles
_HF = None
def set_hindi(on):
    global _HF
    if not on: return
    here = os.path.dirname(os.path.abspath(__file__))
    for d in (os.path.join(here, '..', 'assets', 'fonts'), here, '/usr/share/fonts'):
        for q in ('*Devanagari*Black*.ttf', '*Devanagari*Bold*.ttf', '*Devanagari*.ttf', 'Mangal*.ttf', 'Nirmala*.ttf', 'Lohit*.ttf', 'Hind-*.ttf', 'Mukta-*.ttf'):
            r = sorted(glob.glob(os.path.join(d, '**', q), recursive=True))
            if r: _HF = r[0]; return
    die('Hindi titles need a Hindi font: put NotoSansDevanagari-Bold.ttf next to event_film.py, or write the titles in English')
def font(k, s):
    if _HF: return ImageFont.truetype(_HF, round(s * .92))
    here = os.path.dirname(os.path.abspath(__file__))
    for d in (os.path.join(here, '..', 'assets', 'fonts'), os.path.join(here, 'fonts'), here, '/usr/share/fonts/truetype/lato'):
        p = os.path.join(d, 'Lato-%s.ttf' % k)
        if os.path.exists(p): return ImageFont.truetype(p, s)
    for p in glob.glob('/usr/share/fonts/**/*Bold.ttf', recursive=True): return ImageFont.truetype(p, s)
    die('no font found: copy the Lato-*.ttf files next to event_film.py')
def fit(k, t, s, mw):
    f = font(k, s)
    while f.getlength(t) > mw and s > 20: s -= 2; f = font(k, s)
    return f
def spaced(d, x, y, t, f, c, ls, mid=True):
    w = sum(f.getlength(z) + ls for z in t) - ls; x = x - w / 2 if mid else x
    for z in t: d.text((x, y), z, font=f, fill=c, anchor='ls'); x += f.getlength(z) + ls
def bar(d, x, y, k, n, mid=True, w=84, h=7):
    if n < 2: d.rounded_rectangle((x - 75 if mid else x, y, x + 75 if mid else x + 150, y + h), 3, fill=GOLD + (255,)); return
    g = 14; w = min(w, 900 / n - g); x = x - (n * w + (n - 1) * g) / 2 if mid else x
    for i in range(n): d.rounded_rectangle((x + i * (w + g), y, x + i * (w + g) + w, y + h), 3, fill=GOLD + (255,) if i == k or k == 'all' else (255, 255, 255, 96))
def layer(draw, w=W, h=H):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); draw(ImageDraw.Draw(im)); a = np.asarray(im).astype(np.float32); return a[..., :3][..., ::-1], a[..., 3:] / 255
def over(f, L, a):
    if a <= 0: return f
    rgb, al = L; r = np.flatnonzero(al[..., 0].max(1) > 0)
    if not len(r): return f
    y0, y1 = r[0], r[-1] + 1; g = f.copy(); z = g[y0:y1].astype(np.float32); m = al[y0:y1] * a; g[y0:y1] = np.clip(z + (rgb[y0:y1] - z) * m + .5, 0, 255).astype(np.uint8); return g
def small(J): t = J.title; return '  \u00b7  '.join(x for x in (t['event'], t['date']) if x).upper()
def card(J, big_, sub, k, foot, top):
    n = max(1, len(J.parts))
    def dr(d):
        if top: spaced(d, 960, 352, top, fit('Semibold', top, 31, 1300), SOFT + (255,), 5)
        d.text((960, 520), big_, font=fit('Black', big_, 136, 1700), fill=WHITE + (255,), anchor='ms'); bar(d, 960, 586, k, n if k is not None else 1)
        if sub: d.text((960, 676), sub, font=fit('Bold', sub, 50, 1500), fill=WHITE + (255,), anchor='ms')
        if foot: d.text((960, 990), foot, font=fit('Semibold', foot, 36, 1500), fill=SOFT + (255,), anchor='ms')
    return layer(dr)
def open_card(J): t = J.title; return card(J, t['host'] or t['event'] or 'Event', t['event'] if t['host'] else t['date'], None, t['date'] if t['host'] else '', '')
def part_card(J, k): return card(J, J.parts[k]['title'], 'Part %d of %d' % (k + 1, len(J.parts)), k, J.title['host'], small(J))
def end_card(J, parts=False): return card(J, J.plan.get('thanks', 'Thank You'), J.title['host'], 'all' if parts else None, small(J), '')
def next_card(J, k):
    t = 'Part %d: %s' % (k + 1, J.parts[k]['title'])
    def dr(d):
        f = font('Black', 34); w = f.getlength('COMING NEXT'); d.rounded_rectangle((98, 778, 98 + w + 40, 830), 9, fill=GOLD + (255,)); d.text((118, 816), 'COMING NEXT', font=f, fill=INK + (255,), anchor='ls')
        d.text((96, 922), t, font=fit('Black', t, 92, 1700), fill=WHITE + (255,), anchor='ls'); bar(d, 100, 966, k, len(J.parts), False)
    return layer(dr)
def soft(f, k=.40): s = cv2.GaussianBlur(cv2.resize(f, (480, 270), interpolation=cv2.INTER_AREA), (0, 0), 3.2); return cv2.convertScaleAbs(cv2.resize(s, (W, H), interpolation=cv2.INTER_CUBIC), alpha=k, beta=0)
_g = np.clip((np.arange(H) - 560) / 420, 0, 1).astype(np.float32); _g = .86 * _g * _g * (3 - 2 * _g); _v = np.clip(1 - np.arange(W, dtype=np.float32) / 1500, 0, 1)
SHADE = np.repeat((1 - _g[:, None] * (.62 + .38 * _v[None]))[..., None], 3, 2)
def shade(f): return cv2.multiply(f.astype(np.float32), SHADE).astype(np.uint8)


def label_art(text):
    f = fit('Bold', text, 58, 1400); w = min(W, (int(f.getlength(text)) + 420) // 2 * 2); h, x, b = 300, 96, 150; xs, ys = np.arange(w), np.arange(h)
    gx = np.clip((w - xs) / (w * .55), 0, 1); gx = gx * gx * (3 - 2 * gx); a = (np.exp(-((ys - b) / 70.) ** 2)[:, None] * gx[None]).astype(np.float32) * .58
    im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).text((x + 26, b), text, font=f, fill=255, anchor='lm'); sh = np.asarray(im.filter(ImageFilter.GaussianBlur(5)), np.float32) / 255 * .55; tx = np.asarray(im, np.float32) / 255
    br = Image.new('L', (w, h), 0); ImageDraw.Draw(br).rounded_rectangle((x, b - 34, x + 7, b + 34), 3, fill=255); ba = np.asarray(br, np.float32) / 255; rgb = np.zeros((h, w, 3), np.float32); al = 1 - (1 - a) * (1 - sh)
    for m, c in ((ba, GOLD), (tx, WHITE)): na = m + al * (1 - m); rgb = (np.array(c, np.float32) * m[..., None] + rgb * (al * (1 - m))[..., None]) / np.maximum(na, 1e-6)[..., None]; al = na
    r, g, bl = (rgb[..., i] / 255 for i in range(3)); Y = .2126 * r + .7152 * g + .0722 * bl; hf = lambda z: cv2.resize(z, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    return dict(y=H - h - 20, w=w, h=h, P=((16 + 219 * Y, al), (hf(128 + 224 * (bl - Y) / 1.8556), hf(al)), (hf(128 + 224 * (r - Y) / 1.5748), hf(al))))
def stamp(f, L, k):
    if k <= 0: return f
    g = f.copy()
    for i, (pl, (z, al)) in enumerate(zip(planes(g), L['P'])): s = 1 if i == 0 else 2; r = pl[L['y'] // s:(L['y'] + L['h']) // s, :L['w'] // s]; q = r.astype(np.float32); r[:] = np.clip(q + (z - q) * al * k + .5, 0, 255).astype(np.uint8)
    return g


# ------------------------------------------------------------------ joins, section heads, cards: made from finished pieces, so they are quick
class Made:
    def __init__(s, J, name, n, fn): s.J, s.path, s.n, s.fn = J, os.path.join(PC, 'z_%s.mp4' % name), n, fn
    def make(s):
        if os.path.exists(s.path): return
        E = Enc(s.path, s.J.fps); k = 0
        for f in s.fn(): E.put(f); k += 1
        E.close(); assert k == s.n, (s.path, k, s.n)


def m_join(J, a, b):
    D = J.D; ca, cb = J.C[a], J.C[b]
    def fn():
        for i, (x, y) in enumerate(zip(frames(J, allpieces(J, a)[-1:], ca['F'] - D, D), frames(J, allpieces(J, b)[:1], 0, D))): yield mix(x, y, (i + 1) / (D + 1))
    return Made(J, 'x_%s_%s_%s' % (pid(a), pid(b), h8(ca['sig'], cb['sig'])), D, fn)
def m_head(J, n, label):
    c = J.C[n]; D, F = J.D, c['F']; K = D + 2 * J.GOP; K = K if K <= F - D else F - D; f2 = J.fps / 30
    def fn():
        L = label_art(label) if label else None; e = min(119 * f2, K - 5)
        for q, f in enumerate(frames(J, allpieces(J, n), 0, K)):
            if L: f = stamp(f, L, ease(min((q - 14 * f2) / (11 * f2), (e - q) / (11 * f2))))
            yield dim(f, (q + 1) / (.5 * J.fps + 1))
    return Made(J, 'h_%s_%s' % (pid(n), h8(c['sig'], label, 2)), K, fn)
def m_tail(J, n):
    c = J.C[n]; D = J.D
    def fn():
        for i, f in enumerate(frames(J, allpieces(J, n)[-1:], c['F'] - D, D)): yield dim(f, (D - 1 - i) / D)
    return Made(J, 't_%s_%s' % (pid(n), c['sig']), D, fn)


def spot(J, x, d=.35):
    """[clip, source second] -> clip, edited frame"""
    n = str(x[0]); n = n if n in J.C else next((z for z in J.C if base(z) == base(n) and (len(x) < 2 or any(a <= x[1] <= b for a, b in J.C[z]['segs']))), n); c = J.C.get(n) or die('clip %s is used for a title or picture but is not in the plan' % n)
    if len(x) < 2: return n, int(c['F'] * d)
    for (a, b), o in zip(c['segs'], c['o']):
        if a - .01 <= x[1] <= b: return n, o + round((x[1] - a) * J.fps)
    return n, min(range(c['F']), key=lambda q: abs(src_time(J, c, q) - x[1]))
def src_time(J, c, q):
    for (a, b), o, N in reversed(list(zip(c['segs'], c['o'], c['N']))):
        if q >= o: return a + (q - o) / J.fps
    return c['segs'][0][0]
def pclips(P): return [n for _, c in P['sections'] for n in c]
def cover(J, k): P = J.parts[k]; return spot(J, P.get('cover') or [pclips(P)[0]])
def glimpse(J, k):
    P = J.parts[k]; g = P.get('glimpse')
    if not g: c = pclips(P); g = [[c[int(len(c) * f)]] for f in (.1, .45, .8)]
    return [spot(J, x, .25 + .2 * i) for i, x in enumerate(g[:4])]


CARD, NEXT, END = 5.5, 7.6, 5.
def m_blur(J, name, at, art, secs, outf):
    n, q = at; N = round(secs * J.fps); f2 = J.fps / 30
    def fn():
        T = art()
        for i, f in enumerate(frames(J, allpieces(J, n), min(q, max(0, J.C[n]['F'] - N)), N)): yield yuv(fade(over(soft(bgr(f)), T, ease((i - 12 * f2) / (18 * f2))), min((i + 1) / (16 * f2), (N - 1 - i) / (outf * f2))))
    return Made(J, '%s_%s' % (name, h8(J.C[n]['sig'], q, J.title, J.plan.get('thanks'), [p['title'] for p in J.parts], secs, 1)), N, fn)
def fade(f, d): return f if d >= 1 else cv2.convertScaleAbs(f, alpha=max(0., d), beta=0)
def m_next(J, k):
    G = glimpse(J, k); N = round(NEXT * J.fps); X = round(J.fps / 3); g = len(G); tot = N + X * (g - 1); ln = [tot // g + (i < tot % g) for i in range(g)]; f2 = J.fps / 30
    def fn():
        T = next_card(J, k); i = 0; hold = []
        for j, (n, q) in enumerate(G):
            fr = list(frames(J, allpieces(J, n), min(q, max(0, J.C[n]['F'] - ln[j])), ln[j]))
            for m, z in enumerate(hold): fr[m] = mix(z, fr[m], (m + 1) / (X + 1))
            hold = fr[-X:] if j < g - 1 else []
            for f in fr[:len(fr) - len(hold)]: yield yuv(fade(over(shade(bgr(f)), T, ease((i - 10 * f2) / (16 * f2))), min((i + 1) / (14 * f2), (N - 1 - i) / (20 * f2)))); i += 1
    return Made(J, 'n_%d_%s' % (k + 1, h8([(J.C[n]['sig'], q) for n, q in G], [p['title'] for p in J.parts], 1)), N, fn)


def chain(J, sections):
    """pieces (and the Made objects still to make) for a run of sections"""
    R = []
    for lab, cl in sections:
        for i, n in enumerate(cl):
            m = m_head(J, n, lab) if i == 0 else m_join(J, cl[i - 1], n); R.append(m); u = m.n
            for f, p0, p1 in bodies(J, n):
                if p1 <= u: continue
                R.append((f, 0, p1 - p0, p1 - p0) if p0 >= u else (f, u - p0, p1 - p0, p1 - p0))
            R.append(m_tail(J, n) if i == len(cl) - 1 else None)
    return [x for x in R if x is not None]


def outputs(J):
    """everything to deliver: name -> pieces, sound recipe, chapters"""
    O = []; t = J.title; cd = J.plan.get('cards', {}); order = J.used
    lab = {}
    for l, c in J.film:
        for i, n in enumerate(c): lab[n] = clean_name(l or 'Clip') + (' %d' % (i + 1) if len(c) > 1 else '')
    seen = {}
    for l, c in J.film: seen[l] = seen.get(l, 0) + 1
    if J.plan.get('make', {}).get('clips', True):
        for i, n in enumerate(order):
            P = tallpieces(J, n) if J.C[n]['tall'] else allpieces(J, n)
            O.append(dict(kind='clip', path=os.path.join(J.out, 'Separate clips', '%02d %s.mp4' % (i + 1, lab.get(n, 'Clip'))), L=[(f, 0, b - a, b - a) for f, a, b in P], snd=('clip', n), ch=None))
    if J.film and J.plan.get('make', {}).get('film', True):
        first, last = J.film[0][1][0], J.film[-1][1][-1]; o = spot(J, cd.get('open') or [first]); e = spot(J, cd.get('close') or [last], .5)
        L = [m_blur(J, 'open', o, lambda: open_card(J), CARD, 16)] + chain(J, J.film) + [m_blur(J, 'close', e, lambda: end_card(J), END, 30)]
        O.append(dict(kind='film', path=os.path.join(J.out, J.fname + ' - Full Video.mp4'), L=L, snd=('run', J.film, o, ('end', e)), ch=[t['event'] or 'Title', 'Thank You'], secs=J.film))
    np_ = len(J.parts)
    if np_ and J.plan.get('make', {}).get('parts', True):
        for k, P in enumerate(J.parts):
            o = cover(J, k); L = [m_blur(J, 'part%d' % (k + 1), o, lambda k=k: part_card(J, k), CARD, 16)] + chain(J, P['sections'])
            if k < np_ - 1: L.append(m_next(J, k + 1)); z = ('next', glimpse(J, k + 1)[0])
            else: e = spot(J, cd.get('close') or [pclips(P)[-1]], .5); L.append(m_blur(J, 'thanks', e, lambda: end_card(J, True), END, 30)); z = ('end', e)
            O.append(dict(kind='part%d' % (k + 1), path=os.path.join(J.out, 'Playlist - %d Part%s' % (np_, 's' * (np_ > 1)), 'Part %d - %s.mp4' % (k + 1, clean_name(P['title']))), L=L, snd=('run', P['sections'], o, z), ch=[P['title'], 'Coming next' if k < np_ - 1 else 'Thank You'], secs=P['sections']))
    return O


# ------------------------------------------------------------------ sound
SND = dict(
    speech=(-15.5, 'highpass=f=115,afftdn=nr=12:nf=-36:tn=1,equalizer=f=260:t=q:w=0.9:g=-4,equalizer=f=900:t=q:w=1.4:g=-1.5,equalizer=f=3000:t=q:w=1:g=3.5,equalizer=f=7500:t=q:w=1:g=1.5,agate=threshold=0.045:ratio=2:range=0.38:attack=6:release=230:knee=5:detection=rms,acompressor=threshold=0.13:ratio=2.2:attack=10:release=200:knee=5'),
    talk=(-17, 'highpass=f=120,equalizer=f=3000:t=q:w=1.2:g=2.5,acompressor=threshold=0.05:ratio=2.6:attack=10:release=260:knee=5'),
    music=(-15, 'highpass=f=40'), ambient=(-19, 'highpass=f=100,acompressor=threshold=0.08:ratio=2.4:attack=12:release=280:knee=5'), mute=(0, ''))
def wavp(J, n): c = J.C[n]; return os.path.join(AU, '%s_%s.wav' % (pid(n), h8(c['sig'], c['kind'], SND[c['kind']])))
def curve(n): t = (np.arange(n, dtype=np.float32) + .5) / n; return np.cos(t * np.pi / 2)[:, None], np.sin(t * np.pi / 2)[:, None]


def make_wav(J, n):
    p = wavp(J, n)
    if os.path.exists(p): return
    c = J.C[n]; S = J.S; d = J.D * S; dn, up = curve(d); tgt, fx = SND[c['kind']]; R = []; en = du = 0.; on = c['kind'] != 'mute'
    for i, ((a, b), N) in enumerate(zip(c['segs'], c['N'])):
        f = os.path.join(TMP, '%s_%d.raw' % (pid(n), i)); m = N * S
        if on: run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', '%.4f' % a, '-t', '%.4f' % (N / J.fps + .1), '-i', c['v']['file'], '-vn', '-af', 'aresample=48000:async=1:first_pts=0,%s,volume=-6dB,apad=whole_len=%d,atrim=end_sample=%d' % (fx, m, m), '-ac', '2', '-f', 's16le', f])
        x = np.fromfile(f, np.int16) if on and os.path.exists(f) and os.path.getsize(f) < 4 * m else None
        if not on or x is not None or not os.path.exists(f): np.pad(x if x is not None else np.zeros(0, np.int16), (0, 2 * m - (len(x) if x is not None else 0))).tofile(f)
        R.append(f)
        if on:
            src = np.tile(np.fromfile(f, np.int16), max(1, int(np.ceil(4 * SR / m)))).tobytes() if m < 4 * SR else None
            e = run(['ffmpeg', '-hide_banner', '-nostats', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-' if src else f, '-af', 'ebur128', '-f', 'null', '-'], src).stderr.decode(); q = re.findall(r'I:\s+(-?[\d.]+|nan|-inf) LUFS', e); I = float(q[-1]) if q else -70.
            if I > -60: en += m * 10 ** (I / 10); du += m
    g = float(np.clip(tgt - 10 * np.log10(en / du), -14, 22)) if du else 0.
    w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', 'pipe:0', '-af', 'volume=%.2fdB,alimiter=limit=0.84:attack=4:release=90:level=disabled' % g, '-c:a', 'pcm_s16le', p + '.part.wav'], stdin=subprocess.PIPE); tail = None
    for i, (f, N) in enumerate(zip(R, c['N'])):
        x = np.memmap(f, np.int16, 'r').reshape(-1, 2); m = N * S; a = 0; z = m - d if i < len(R) - 1 else m
        if tail is not None: w.stdin.write(np.clip(np.round(x[:d] * up + tail * dn), -32768, 32767).astype(np.int16).tobytes()); a = d
        for k in range(a, z, SR * 20): w.stdin.write(x[k:min(z, k + SR * 20)].tobytes())
        tail = np.array(x[z:]) if z < m else None; del x
    w.stdin.close()
    if w.wait(): raise RuntimeError('sound of clip %s failed' % n)
    for f in R: rm(f)
    os.replace(p + '.part.wav', p)


def pcm(J, n, a=0, cnt=None):
    c = J.C[n]; cnt = c['F'] - a if cnt is None else cnt; w = wave.open(wavp(J, n)); L = w.getnframes(); a = min(a * J.S, L); w.setpos(a); x = np.frombuffer(w.readframes(cnt * J.S), np.int16).reshape(-1, 2).astype(np.float32); m = cnt * J.S
    return np.pad(x, ((0, m - len(x)), (0, 0))) if len(x) < m else x[:m]
def ramp(x, i, o):
    i, o = int(i * SR), int(o * SR)
    if i: x[:i] *= np.linspace(0, 1, i, dtype=np.float32)[:, None]
    if o: x[-o:] *= np.linspace(1, 0, o, dtype=np.float32)[:, None]
    return x


def make_sound(J, snd, m4a, total):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', 'pipe:0', '-c:a', 'aac', '-b:a', '192k', m4a + '.part.m4a'], stdin=subprocess.PIPE); n_out = 0
    def out(x):
        nonlocal n_out
        p.stdin.write(np.clip(np.round(x), -32768, 32767).astype(np.int16).tobytes()); n_out += len(x)
    D, d = J.D, J.D * J.S; dn, up = curve(d); li = np.linspace(0, 1, d, dtype=np.float32)[:, None]
    def body(n):
        F = J.C[n]['F']
        for q in range(D, F - D, 20 * J.fps): out(pcm(J, n, q, min(20 * J.fps, F - D - q)))
    def track_(cl):
        tail = None
        for n in cl: h_ = pcm(J, n, 0, D); out(h_ * li if tail is None else h_ * up + tail * dn); body(n); tail = pcm(J, n, J.C[n]['F'] - D, D)
        out(tail * li[::-1])
    if snd[0] == 'clip': track_([snd[1]])
    else:
        _, secs, o, z = snd; under = dict(speech=-9, talk=-8, music=-7, ambient=-4, mute=0)
        def bed(at, s, gain, i, f): n, q = at; N = round(s * J.fps); q = min(q, max(0, J.C[n]['F'] - N)); return ramp(pcm(J, n, q, N) * 10 ** (gain / 20), i, f)
        out(bed(o, CARD, under[J.C[o[0]]['kind']], .8, 1.))
        for _, cl in secs: track_(cl)
        if z[0] == 'next': sp = J.C[z[1][0]]['kind'] == 'speech'; out(bed(z[1], NEXT, -1.5, .15 if sp else .5, .35 if sp else .9))
        else: out(bed(z[1], END, under[J.C[z[1][0]]['kind']] + 3, .4, 2.2))
    p.stdin.close()
    if p.wait(): raise RuntimeError('sound track failed')
    if n_out != total * J.S: raise RuntimeError('sound length %d does not match picture %d' % (n_out, total * J.S))
    os.replace(m4a + '.part.m4a', m4a)


# ------------------------------------------------------------------ writing MP4 files from pieces, without re-encoding
def boxes(b, o=0, e=None):
    e = len(b) if e is None else e; R = []
    while o + 8 <= e:
        s, t = struct.unpack('>I4s', b[o:o + 8]); h = 8
        if s == 1: s = struct.unpack('>Q', b[o + 8:o + 16])[0]; h = 16
        s = s or e - o; R.append((t.decode('latin1'), o, h, s)); o += s
    return R
def moov(f):
    with open(f, 'rb') as F:
        F.seek(0, 2); n = F.tell(); o = 0
        while o < n:
            F.seek(o); s, t = struct.unpack('>I4s', F.read(8)); s = struct.unpack('>Q', F.read(8))[0] if s == 1 else s or n - o
            if t == b'moov': F.seek(o); return F.read(s)
            o += s
def find(b, path):
    o, e, r = 8, len(b), None
    for p in path:
        for t, a, h, s in boxes(b, o, e):
            if t == p: o, e, r = a + h, a + s, (a, s); break
        else: return None
    return b[r[0]:r[0] + r[1]]
def u32(b, o, n): return np.frombuffer(b, '>u4', n, o).astype(np.int64)
STBL = ['trak', 'mdia', 'minf', 'stbl']
def table(m, pre):
    g = lambda x: find(m, pre + [x]); z = g('stsz'); us, n = struct.unpack('>II', z[12:20]); size = np.full(n, us, np.int64) if us else u32(z, 20, n)
    c = g('stco'); off = u32(c, 16, struct.unpack('>I', c[12:16])[0]) if c else np.frombuffer(g('co64'), '>u8', -1, 16).astype(np.int64)
    s = g('stsc'); k = struct.unpack('>I', s[12:16])[0]; r = u32(s, 16, 3 * k).reshape(-1, 3); per = np.zeros(len(off), np.int64)
    for i in range(k): per[r[i, 0] - 1:(r[i + 1, 0] - 1 if i + 1 < k else len(off))] = r[i, 1]
    so = np.zeros(n, np.int64); q = 0
    for o, p in zip(off, per): so[q:q + p] = o + np.concatenate([[0], np.cumsum(size[q:q + p])[:-1]]); q += p
    ct = g('ctts'); ss = g('stss')
    if ct: x = u32(ct, 16, 2 * struct.unpack('>I', ct[12:16])[0]).reshape(-1, 2); ct = np.repeat(x[:, 1], x[:, 0])
    st = g('stsd'); e = st[16:]; sub = [e[a:a + z_] for t, a, h, z_ in boxes(e, 86) if t != 'btrt'] if e[4:8] == b'avc1' else None
    if sub is not None: x = e[8:86] + b''.join(sub); st = struct.pack('>I4s', len(x) + 24, b'stsd') + st[8:16] + struct.pack('>I4s', len(x) + 8, e[4:8]) + x
    return dict(n=n, size=size, off=so, ctts=ct, key=u32(ss, 16, struct.unpack('>I', ss[12:16])[0]) - 1 if ss else np.arange(n), stsd=st)
_T = {}
def track(f):
    if f not in _T: m = moov(f); _T[f] = dict(table(m, STBL), m=m)
    return _T[f]
def seg(p):
    f, s, e, tot = p; t = track(f)
    if t['n'] != tot: raise RuntimeError('%s has %d frames, expected %d' % (f, t['n'], tot))
    if s not in t['key'] or (e < tot and e not in t['key']): raise RuntimeError('%s cannot be cut at frame %d' % (f, s))
    ct = t['ctts'] if t['ctts'] is not None else np.full(t['n'], 1024); ct = ct[s:e]; ct = ct + 1024 - (np.arange(e - s) * 512 + ct).min()
    return dict(f=f, n=e - s, size=t['size'][s:e], off=t['off'][s:e], ctts=ct, key=t['key'][(t['key'] >= s) & (t['key'] < e)] - s, stsd=t['stsd'])
def box(t, *p): b = b''.join(p); return struct.pack('>I4s', len(b) + 8, t.encode()) + b
def full(t, *p): return box(t, b'\0\0\0\0', *p)
def tup(x): return (x.path, 0, x.n, x.n) if isinstance(x, Made) else x


def write_mp4(J, L, m4a, out, chapters, limit):
    """returns True when complete; an interrupted file goes on where it stopped"""
    t0 = time.time(); V = [seg(tup(x)) for x in L]; A = dict(table(moov(m4a), STBL), m=moov(m4a)); part = out + '.part'
    if any(v['stsd'] != V[0]['stsd'] for v in V): raise RuntimeError('pieces differ in format')
    vs = np.concatenate([v['size'] for v in V]); ct = np.concatenate([v['ctts'] for v in V]); vo = np.concatenate([v['off'] for v in V]); fi = np.repeat(np.arange(len(V)), [v['n'] for v in V]); N = len(vs)
    ks = np.concatenate([v['key'] + q for v, q in zip(V, np.cumsum([0] + [v['n'] for v in V[:-1]]))]); G = J.fps // 2; nv = (N + G - 1) // G; an = A['n']
    ab = np.minimum(np.ceil(np.arange(1, nv + 1) * G / J.fps * SR / 1024).astype(int), an); ab[-1] = an; aa = np.concatenate([[0], ab[:-1]]); vper = np.minimum(G, N - np.arange(nv) * G); aper = ab - aa
    vsz = np.add.reduceat(vs, np.arange(nv) * G); ac = np.concatenate([[0], np.cumsum(A['size'])]); asz = ac[ab] - ac[aa]; ms = round(N * 1000 / J.fps); vm = track(V[0]['f'])['m']; ad = struct.unpack('>I', find(A['m'], ['trak', 'mdia', 'mdhd'])[24:28])[0]
    def trak(m, dur, stbl, elst=None):
        def walk(b):
            R = []
            for t, a, h, s in boxes(b, 8):
                x = b[a:a + s]
                if t == 'tkhd': x = x[:20] + struct.pack('>I', 1 if elst else 2) + x[24:28] + struct.pack('>I', ms) + x[32:]
                elif t == 'mdhd': x = x[:24] + struct.pack('>I', dur) + x[28:]
                elif t == 'elst': x = x[:12] + struct.pack('>II', 1, ms) + (elst or x[-8:])
                elif t == 'stbl': x = stbl
                elif t in ('mdia', 'minf', 'edts'): x = walk(x)
                elif t in ('udta', 'tref'): continue
                R.append(x)
            return box(b[4:8].decode(), *R)
        return walk(find(m, ['trak']))
    def stsc(per): k = np.flatnonzero(np.concatenate([[True], per[1:] != per[:-1]])); r = np.stack([k + 1, per[k], np.ones(len(k), int)], 1); return full('stsc', struct.pack('>I', len(r)), r.astype('>u4').tobytes())
    def head(base):
        co = base + np.concatenate([[0], np.cumsum(vsz + asz)[:-1]]); ao = co + vsz; k = aper > 0; i = np.flatnonzero(np.concatenate([[True], ct[1:] != ct[:-1]])); cn = np.diff(np.concatenate([i, [N]]))
        vst = box('stbl', V[0]['stsd'], full('stts', struct.pack('>III', 1, N, 512)), full('stss', struct.pack('>I', len(ks)), (ks + 1).astype('>u4').tobytes()), full('ctts', struct.pack('>I', len(cn)), np.stack([cn, ct[i]], 1).astype('>u4').tobytes()), stsc(vper), full('stsz', struct.pack('>II', 0, N), vs.astype('>u4').tobytes()), full('co64', struct.pack('>I', nv), co.astype('>u8').tobytes()))
        ast = [A['stsd'], find(A['m'], STBL + ['stts']), stsc(aper[k]), full('stsz', struct.pack('>II', 0, an), A['size'].astype('>u4').tobytes()), full('co64', struct.pack('>I', int(k.sum())), ao[k].astype('>u8').tobytes())] + [y for y in (find(A['m'], STBL + [x]) for x in ('sgpd', 'sbgp')) if y]
        mv = find(vm, ['mvhd']); mv = mv[:20] + struct.pack('>II', 1000, ms) + mv[28:-4] + struct.pack('>I', 3); ud = b''
        if chapters: ud = box('udta', box('chpl', struct.pack('>IIB', 0x01000000, 0, min(255, len(chapters))), *[struct.pack('>QB', int(t * 1e7), len(n.encode()[:255])) + n.encode()[:255] for t, n in chapters[:255]]))
        return box('ftyp', b'isom\0\0\2\0isomiso2avc1mp41') + box('moov', mv, trak(vm, N * 512, vst, struct.pack('>iI', 1024, 0x10000)), trak(A['m'], ad, box('stbl', *ast)), ud)
    tot = int((vsz + asz).sum()); base = len(head(0)) + 16; h = head(base) + struct.pack('>I4sQ', 1, b'mdat', tot + 16); assert len(h) == base; size = base + tot
    pos = base + np.concatenate([[0], np.cumsum(vsz + asz)]); done = max(0, os.path.getsize(part) - (64 << 20)) if os.path.exists(part) else 0; k = int(np.searchsorted(pos, done, 'right')) - 1 if done >= base else 0
    if os.path.exists(part):
        with open(part, 'rb') as F: k = k if F.read(base) == h else 0
    F = open(part, 'r+b' if os.path.exists(part) else 'wb')
    if k == 0: F.write(h)
    F.seek(int(pos[k])); F.truncate(); af = open(m4a, 'rb'); cur = -1; pf = None; buf = []; bl = 0
    while k < nv:
        for j in range(k * G, min(N, k * G + G)):
            if fi[j] != cur: cur = fi[j]; pf and pf.close(); pf = open(V[cur]['f'], 'rb')
            pf.seek(vo[j]); buf.append(pf.read(vs[j]))
        for j in range(aa[k], ab[k]): af.seek(A['off'][j]); buf.append(af.read(A['size'][j]))
        bl += int(vsz[k] + asz[k]); k += 1
        if bl > 16 << 20 or k == nv:
            F.write(b''.join(buf)); F.flush(); buf = []; bl = 0
            if time.time() - t0 > limit and k < nv: F.close(); return False
    F.close(); assert os.path.getsize(part) == size; os.replace(part, out); return True


# ------------------------------------------------------------------ thumbnails
def thumb(J, k):
    P = J.parts[k]; x = P.get('thumb') or P.get('cover') or [pclips(P)[0]]; n, q = spot(J, x); f = bgr(next(frames(J, allpieces(J, n), q, 1)))
    if len(x) > 2 and x[2] == 'right': f = f[108:972, :1536]
    f = cv2.resize(f, (1280, 720), interpolation=cv2.INTER_AREA).astype(np.float32); X = np.clip(1 - np.arange(1280, dtype=np.float32) / 900, 0, 1); X = X * X * (3 - 2 * X); y = np.clip((np.arange(720, dtype=np.float32) - 300) / 420, 0, 1)
    m = 1 - (1 - .80 * X[None]) * (1 - .55 * (y[:, None] ** 1.5) * (1 - .5 * np.arange(1280)[None] / 1280)); f = f * (1 - m[..., None]) + np.array([22, 12, 30], np.float32) * m[..., None]; wd = P['title'].split(); s = 118
    while True:
        fo = font('Black', s); L = ['']
        for z in wd: t = (L[-1] + ' ' + z).strip(); L = L[:-1] + [t] if fo.getlength(t) <= 560 or not L[-1] else L + [z]
        if (len(L) <= 3 and max(fo.getlength(z) for z in L) <= 860) or s < 50: break
        s -= 6
    foot = '  |  '.join(z for z in ((J.title['event'] + ' ' + (re.findall(r'20\d\d', J.title['date']) or [''])[-1]).strip(), J.title['host']) if z)
    def dr(d):
        t = 'PART %d' % (k + 1); f1 = font('Black', 54); w = f1.getlength(t); y = 700 - 110 - int(s * .95) * len(L) - 60; d.rounded_rectangle((56, y - 62, 56 + w + 48, y + 18), 12, fill=GOLD + (255,)); d.text((80, y), t, font=f1, fill=INK + (255,), anchor='ls'); y += 30 + s * .9
        for z in L: d.text((52, y), z, font=fo, fill=WHITE + (255,), anchor='ls'); y += s * .95
        bar(d, 56, 622, k, len(J.parts), False, 62, 8); d.text((56, 680), foot, font=fit('Bold', foot, 28, 1160), fill=SOFT + (255,), anchor='ls')
    rgb, al = layer(dr, 1280, 720); return np.clip(f + (rgb - f) * al + .5, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ go
def total(L): return sum(x.n if isinstance(x, Made) else x[2] - x[1] for x in L)
def chapters(J, o):
    if not o['ch']: return None
    g = round(CARD * J.fps); R = [(0., o['ch'][0])]
    for l, c in o['secs']: R.append((g / J.fps, l or 'Chapter')); g += sum(J.C[n]['F'] for n in c) - J.D * (len(c) - 1)
    return R + [(g / J.fps, o['ch'][1])]


def cmd_go(a):
    J = Job(); lk = open(os.path.join(WORK, 'lock'), 'w')
    try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: print('Another run is still working. Try again in a minute.'); return
    miss = [n for n in J.used if not os.path.exists(os.path.join(SC, '%03d.json' % base(n)))]
    if miss: die('run "sheets" first; clips not looked at yet: %s' % miss)
    fresh(J); left = lambda: a.limit - (time.time() - T0); sp = rj(os.path.join(WORK, 'speed.json'), 1.0); jobs = render_jobs(J)
    cost = lambda j: (j[3] - j[2]) / J.fps * (2.9 if J.C[j[0]]['tall'] else 1.8) + 3; tot = sum(cost(j) for j in jobs); todo = [j for j in jobs if not all(os.path.exists(x) for x in j[4] + [lum(j[0], j[1])])]; n0 = 0
    while todo:
        fits = [j for j in todo if cost(j) * sp * 1.1 < left()]
        if not fits and n0: break
        j = (fits or todo)[0]; t = time.time(); render_one(J, j); sp = .6 * sp + .4 * (time.time() - t) / cost(j); sp = float(np.clip(sp, .1, 6)); todo.remove(j); n0 += 1; wj(os.path.join(WORK, 'speed.json'), sp)
        if left() < 5: break
    if todo: r = sum(cost(j) for j in todo); print('RUN AGAIN: rendering %.0f%% done, about %.0f minutes left' % (100 * (1 - r / tot), r * sp / 60)); return
    def later(m): print('RUN AGAIN: ' + m)
    did = n0 > 0        # every run finishes at least one piece of work, however small the limit
    for n in J.used:
        fin, did = even_out(J, n, left, did)
        if not fin: return later('evening out dark moments')
    need = [n for n in J.used if not os.path.exists(wavp(J, n))]
    for i in range(0, len(need), 3):
        if left() < 25 and did: return later('sound, %d clips left' % (len(need) - i))
        with ThreadPoolExecutor(3) as ex: list(ex.map(lambda n: make_wav(J, n), need[i:i + 3]))
        did = True
    O = outputs(J); seen = set()
    for x in [x for o in O for x in o['L'] if isinstance(x, Made)]:
        if x.path in seen or os.path.exists(x.path): continue
        if left() < 5 + x.n / 9 * max(.6, sp) and did: return later('titles and joins')
        x.make(); seen.add(x.path); did = True
    S = rj(os.path.join(WORK, 'done.json'), {}); keep = {o['path'] for o in O}
    if J.parts and J.plan.get('make', {}).get('parts', True):
        d = os.path.join(J.out, 'Playlist - %d Part%s' % (len(J.parts), 's' * (len(J.parts) > 1)), 'Thumbnails'); os.makedirs(d, exist_ok=True)
        for k, P in enumerate(J.parts):
            f = os.path.join(d, 'Part %d - %s.jpg' % (k + 1, clean_name(P['title']))); x = P.get('thumb') or P.get('cover') or [pclips(P)[0]]; g = h8(J.C[spot(J, x)[0]]['sig'], x, P['title'], J.title, len(J.parts), 1); keep.add(f)
            if S.get(f) != g or not os.path.exists(f): cv2.imwrite(f, thumb(J, k), [cv2.IMWRITE_JPEG_QUALITY, 92]); S[f] = g; wj(os.path.join(WORK, 'done.json'), S)
    for i, o in enumerate(O):
        g = h8([os.path.basename(tup(x)[0]) + str(tup(x)[1:]) for x in o['L']], [J.C[n]['sig'] + J.C[n]['kind'] for n in J.used if any((pid(n) + '_') in os.path.basename(tup(x)[0]) for x in o['L'])], repr(o['snd']), chapters(J, o))
        if S.get(o['path']) == g and os.path.exists(o['path']): continue
        if left() < 12 and did: return later('writing files, %d left' % (len(O) - i))
        did = True
        os.makedirs(os.path.dirname(o['path']), exist_ok=True); m = os.path.join(AU, 'mix_%s.m4a' % g); N = total(o['L'])
        if not os.path.exists(m):
            make_sound(J, o['snd'], m, N)
        if not write_mp4(J, o['L'], m, o['path'], chapters(J, o), max(3, left() - 6)): return later('writing ' + os.path.basename(o['path']))
        rm(m); S[o['path']] = g; wj(os.path.join(WORK, 'done.json'), S)
    print('ALL DONE. Files are in ' + J.out)
    for o in O:
        if o['kind'] != 'clip': print('  %s  %s  %.2f GB' % (os.path.relpath(o['path'], J.out), mmss(total(o['L']) / J.fps), os.path.getsize(o['path']) / 1e9))
    nc = sum(o['kind'] == 'clip' for o in O)
    if nc: print('  Separate clips: %d files' % nc)
    f = [o for o in O if o['kind'] == 'film']
    if f: print('  Chapters for the full film: ' + ' | '.join('%s %s' % (mmss(t), n) for t, n in chapters(J, f[0])))
    old = [x for x in S if x not in keep and os.path.exists(x)]
    if old: print('  No longer part of the plan (safe to delete): ' + ', '.join(os.path.relpath(x, J.out) for x in old))


def cmd_plan(a):
    J = Job(); un = [n for n in J.V if n not in {base(x) for x in J.used} and n not in {base(x) for x in J.plan.get('skip', [])}]
    def show(L, ind=''):
        T = 0
        for l, c in L: f = (sum(J.C[n]['F'] for n in c) - J.D * (len(c) - 1)) / J.fps; T += f; print('%s%6s  %-34s clips %s' % (ind, mmss(f), l or '(no label)', ', '.join(c)))
        return T
    if J.film: print('FULL FILM'); print('total %s' % mmss(show(J.film) + CARD + END))
    for k, P in enumerate(J.parts): print('PART %d: %s' % (k + 1, P['title'])); print('   total %s' % mmss(show(P['sections'], '   ') + CARD + (NEXT if k < len(J.parts) - 1 else END)))
    kept = sum(c['F'] for c in J.C.values()) / J.fps; print('kept %.1f of %.1f minutes' % (kept / 60, sum(v['dur'] for v in J.V.values()) / 60))
    if un: print('WARNING: not used and not listed in "skip": clips %s' % un)
    if J.parts and J.film:
        d = set(n for _, c in J.film for n in c) - set(n for P in J.parts for n in pclips(P))
        if d: print('WARNING: in the film but in no part: clips %s' % sorted(d, key=pid))
    for n in J.used:
        if J.C[n]['tall'] and not {n, str(base(n))} & set(J.plan.get('tall', {})): print('note: tall clip %s has no "tall" choice; using a blurred background' % n)
    for x in outputs(J): total(x['L'])


# ------------------------------------------------------------------ checking the result
def timeline(J, name):
    O = {o['kind']: o for o in outputs(J) if o['kind'] != 'clip'}
    if name not in O: die('nothing called "%s"; use one of %s' % (name, sorted(O)))
    R = []; q = 0
    for x in O[name]['L']: f, s, e, t = tup(x); R.append((f, s, e, q)); q += e - s
    if any(not os.path.exists(r[0]) for r in R): die('not everything is rendered yet: run "go" first')
    return R, q


def cmd_look(a):
    J = Job(); R, N = timeline(J, a.name); tw, cols = (192, 10) if not a.at else (240, 8); th = tw * 9 // 16; Q = []
    if a.at:
        sec = lambda x: sum(float(p) * 60 ** i for i, p in enumerate(reversed(x.split(':'))))
        for z in a.at: r, _, st = z.partition('@'); p, _, q = r.partition('-'); p, q = sec(p), sec(q or p); st = float(st or max(.5, (q - p) / 40)); Q += [round(t * J.fps) for t in np.arange(p, q + 1e-6, st)]
    else: Q = list(range(0, N, round(a.every * J.fps)))
    B = {}
    for g in sorted(set(min(N - 1, q) for q in Q)):
        i = max(k for k, r in enumerate(R) if r[3] <= g); B.setdefault(i, []).append((g - R[i][3] + R[i][1], g))
    def one(i):
        v = B[i]; r = run(['ffmpeg', '-nostdin', '-v', 'error', '-threads', '1', '-i', R[i][0], '-vf', "select='%s',scale=%d:%d:flags=area" % ('+'.join('eq(n\\,%d)' % k for k, _ in v), tw, th), *PASS, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-']).stdout; x = np.frombuffer(r, np.uint8).reshape(-1, th, tw, 3); return [(g, x[k].copy()) for k, (_, g) in enumerate(v) if k < len(x)]
    with ThreadPoolExecutor(4) as ex: P = sorted((y for z in ex.map(one, B) for y in z), key=lambda y: y[0])
    T = []
    for g, im in P: l = mmss(g / J.fps) + ('.%d' % int(g / J.fps * 10 % 10) if a.at else ''); cv2.rectangle(im, (0, 0), (8 * len(l) + 3, 13), (0, 0, 0), -1); cv2.putText(im, l, (2, 11), 0, .38, (0, 255, 255), 1, cv2.LINE_AA); T.append(im)
    save_sheets(J, T, cols, 12, a.name + ('_close' if a.at else ''))


def cmd_scan(a):
    J = Job(); R, N = timeline(J, a.name); d = os.path.join(WORK, 'scan'); os.makedirs(d, exist_ok=True); win = cv2.createHanningWindow((192, 108), cv2.CV_32F)
    def key(f): return os.path.join(d, os.path.basename(f)[:-4] + '_%d.npy' % int(os.path.getmtime(f)))
    def one(r):
        o = key(r[0])
        if os.path.exists(o) or time.time() - T0 > a.limit: return
        p = run(['ffmpeg', '-nostdin', '-hide_banner', '-threads', '1', '-skip_frame', 'bidir', '-skip_loop_filter', 'all', '-i', r[0], '-vf', 'scale=192:108:flags=area,format=gray,showinfo', *PASS, '-f', 'rawvideo', '-']); x = np.frombuffer(p.stdout, np.uint8).reshape(-1, 108, 192).astype(np.float32); t = [float(z) for z in re.findall(r'pts_time:\s*(-?[\d.]+)', p.stderr.decode(errors='ignore'))][:len(x)]; q = []; pv = None; pt = 0.
        for k, g in enumerate(x):
            m = 0.
            if pv is not None and t[k] > pt: (dx, dy), _ = cv2.phaseCorrelate(pv, g, win); m = math.hypot(dx, dy) / 192 / (t[k] - pt)
            q.append((t[k], cv2.Laplacian(g, cv2.CV_32F).var(), g.mean() / 255, m)); pv, pt = g, t[k]
        np.save(o, np.array(q))
    with ThreadPoolExecutor(4) as ex: list(ex.map(one, R))
    if any(not os.path.exists(key(r[0])) for r in R): print('RUN AGAIN: scanning is not finished'); return
    A = []
    for f, s, e, q in R:
        x = np.load(key(f)); x = x[(x[:, 0] * J.fps >= s - .5) & (x[:, 0] * J.fps < e - .5)].copy(); x[:, 0] += (q - s) / J.fps; A.append(x)
    A = np.concatenate(A); t, sh, br, mv = A.T; fades = [0, N / J.fps]; g = round(CARD * J.fps); O = [o for o in outputs(J) if o['kind'] == a.name][0]
    for l, c in O['secs']: fades.append(g / J.fps); g += sum(J.C[n]['F'] for n in c) - J.D * (len(c) - 1)
    fades = np.array(fades + [g / J.fps]); med = lambda y, w: np.array([np.median(y[np.searchsorted(t, z - w):np.searchsorted(t, z + w) + 1]) for z in t])
    far = np.array([np.abs(fades - z).min() > .9 for z in t]) & (t > CARD) & (t < g / J.fps); bad = far & ((sh < .22 * med(sh, 15)) | (mv > 1.1)); dark = far & (br < .62 * med(br, 25)) & (br < .3); F = []
    for nm, b, mn in (('blur or camera swing', bad, .25), ('dark', dark, 1.5)):
        i = 0
        while i < len(t):
            if not b[i]: i += 1; continue
            j = i
            while j + 1 < len(t) and (b[j + 1] or (j + 3 < len(t) and b[j + 2:j + 4].any())): j += 1
            if t[j] - t[i] >= mn: F.append((t[i], t[j], nm))
            i = j + 1
    def where(z):
        g = CARD
        for l, c in O['secs']:
            for i, n in enumerate(c):
                x = J.C[n]['F'] / J.fps
                if z < g + x - (J.D / J.fps if i < len(c) - 1 else 0): return n, src_time(J, J.C[n], int((z - g) * J.fps))
                g += x - (J.D / J.fps if i < len(c) - 1 else 0)
        return '0', 0
    print('%d moments checked, %d to look at' % (len(t), len(F)))
    for x, y, nm in sorted(F): n, s = where(x); print('  %s-%s  %s  (clip %s, %.1f s in the original)' % (mmss(x) + '.%d' % (x * 10 % 10), mmss(y) + '.%d' % (y * 10 % 10), nm, n, s))


def cmd_cards(a):
    J = Job(); I = []; s = lambda f: cv2.resize(f, (640, 360), interpolation=cv2.INTER_AREA)
    if any(not all(os.path.exists(x) for x in j[4]) for j in render_jobs(J)): die('run "go" until rendering is finished first')
    for x in dict.fromkeys(m.path for o in outputs(J) for m in o['L'] if isinstance(m, Made) and os.path.basename(m.path).startswith(('z_open', 'z_part', 'z_n_', 'z_close', 'z_thanks')) and (m.make() or True)):
        n = track(x)['n']; I.append(s(bgr(next(frames(J, [(x, 0, n)], n // 5 if '_n_' in x else n // 2, 1)))))
    I += [s(thumb(J, k)) for k in range(len(J.parts))]; save_sheets(J, I, 4, 8, 'cards')


def cmd_verify(a):
    J = Job(); S = rj(os.path.join(WORK, 'verified.json'), {}); bad = 0; O = outputs(J); left = 0
    for o in O:
        f = o['path']; nm = os.path.relpath(f, J.out)
        if not os.path.exists(f): print('MISSING', nm); bad += 1; continue
        g = '%d_%d' % (os.path.getsize(f), int(os.path.getmtime(f)))
        if S.get(f) == g: continue
        if time.time() - T0 > a.limit: left += 1; continue
        N = total(o['L']); V = [seg(tup(x)) for x in o['L']]; t = table(moov(f), STBL); er = '' if t['n'] == N and (t['size'] == np.concatenate([v['size'] for v in V])).all() else 'length differs'
        vo = np.concatenate([v['off'] for v in V]); fi = np.repeat(np.arange(len(V)), [v['n'] for v in V]); F = open(f, 'rb'); cur = -1
        for i in range(N):
            if er: break
            if fi[i] != cur: cur = fi[i]; p = open(V[cur]['f'], 'rb')
            F.seek(t['off'][i]); p.seek(vo[i])
            if F.read(t['size'][i]) != p.read(t['size'][i]): er = 'picture data differs at %s' % mmss(i / J.fps)
        d = N / J.fps
        for z in {0, d * .37, d * .71, max(0, d - 1.5)}: er += run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', '%.2f' % z, '-t', '1', '-i', f, '-f', 'null', '-']).stderr.decode()[:150]
        q = json.loads(run(['ffprobe', '-v', 'error', '-print_format', 'json', '-show_streams', f]).stdout)['streams']; ds = [float(x['duration']) for x in q]
        if len(ds) != 2 or abs(ds[0] - ds[1]) > .06: er += ' sound and picture length differ %s' % ds
        if er: print('BAD', nm, er); bad += 1
        else:
            S[f] = g; wj(os.path.join(WORK, 'verified.json'), S)
            if o['kind'] != 'clip': r = run(['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-i', f, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-']).stderr.decode(); print('ok  %-52s %6s  loudness %s  peak %s' % (nm, mmss(d), re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1], re.findall(r'Peak:\s+(-?[\d.]+)', r)[-1]))
    print('RUN AGAIN: %d files left to check' % left if left else 'ALL CHECKED: %d files, %d problems' % (len(O), bad))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest='cmd', required=True)
    q = s.add_parser('init'); q.add_argument('--src', required=True); q.add_argument('--out'); q.add_argument('--fps', type=int, choices=(24, 25, 30, 50, 60))
    q = s.add_parser('sheets'); q.add_argument('--every', type=float); q.add_argument('--limit', type=float, default=150)
    q = s.add_parser('pauses'); q.add_argument('clip', type=int); q.add_argument('start', type=float); q.add_argument('end', type=float)
    s.add_parser('plan'); s.add_parser('cards'); q = s.add_parser('go'); q.add_argument('--limit', type=float, default=150)
    q = s.add_parser('scan'); q.add_argument('name', nargs='?', default='film'); q.add_argument('--limit', type=float, default=150)
    q = s.add_parser('look'); q.add_argument('name', nargs='?', default='film'); q.add_argument('--every', type=float, default=5); q.add_argument('--at', nargs='+')
    q = s.add_parser('verify'); q.add_argument('--limit', type=float, default=140)
    a = p.parse_args(); globals()['cmd_' + a.cmd](a)


if __name__ == '__main__': main()
