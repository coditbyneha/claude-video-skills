#!/usr/bin/env python3
"""Find the beat grid, the drop and a reel window in a song.
  python3 analyze_audio.py song.mp3 [--length 30] [--pre 11.5] [--drop SECONDS] [--end SECONDS]
Writes work/audio.json (read by render.py) and work/seg.wav (the trimmed song, checked not silent)."""
import argparse, json, os, subprocess, sys
import numpy as np
try:
    import librosa
except ImportError:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--break-system-packages', 'librosa'], check=True)
    import librosa

ap = argparse.ArgumentParser()
ap.add_argument('song'); ap.add_argument('--length', type=float, default=30.); ap.add_argument('--pre', type=float, default=11.5)
ap.add_argument('--drop', type=float); ap.add_argument('--end', type=float)
a = ap.parse_args(); os.makedirs('work', exist_ok=True); FPS = 30

y, sr = librosa.load(a.song, sr=22050); dur = len(y) / sr; hop = 256
S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop)); f = librosa.fft_frequencies(sr=sr, n_fft=2048)
tt = librosa.times_like(S[0], sr=sr, hop_length=hop)
o = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
tempo, beats = librosa.beat.beat_track(onset_envelope=o, sr=sr, hop_length=hop, units='time')
period = float(np.median(np.diff(beats))); lo = S[f < 150].sum(0); rms = np.sqrt((S ** 2).mean(0))

def mean(x, a_, b_):
    m = (tt >= a_) & (tt < b_); return float(x[m].mean()) if m.any() else 0.
sec = [mean(rms, s, s + 1) for s in range(int(dur) + 1)]; mx = max(sec)
print(f'tempo {float(np.atleast_1d(tempo)[0]):.1f} bpm, beat {period:.3f}s, song {dur:.1f}s')
print('energy per second (0-9):', ''.join(str(min(9, int(9 * v / mx))) for v in sec))
quiet = np.percentile(rms, 50) * .15
def gap_before(t):
    m = (tt >= t - .8) & (tt < t - .03); q = tt[m][rms[m] < quiet]
    return [float(q.min()), t] if len(q) >= 3 else None
def refine(t):
    m = (tt >= t - .4) & (tt <= t + .4); return float(tt[m][np.argmax(o[m])])
cand, thr = [], np.percentile(lo, 60)
for t0 in np.arange(12, dur - 6, .1):
    aft, bef = mean(lo, t0, t0 + 2), mean(lo, t0 - 2, t0)
    if aft >= thr:
        t1 = refine(t0); g = gap_before(t1); cand.append((aft / (bef + 1e-9) * (2 if g else 1), t1, g))
cand.sort(key=lambda c: -c[0]); drops = []
for c in cand:
    if all(abs(c[1] - d[1]) > 8 for d in drops): drops.append(c)
    if len(drops) == 3: break
print('drop candidates:', '  '.join(f'{d:.2f}s (x{r:.1f}{", silence gap before" if g else ""})' for r, d, g in drops))

drop = refine(a.drop) if a.drop else drops[0][1]; gap = gap_before(drop)
to = librosa.times_like(o, sr=sr, hop_length=hop); os_ = np.maximum.reduce([np.roll(o, k) for k in (-2, -1, 0, 1, 2)])
def fit(p):
    ks = np.arange(-int(12 / p), int(min(20, dur - drop) / p)); return float(np.interp(drop + ks * p, to, os_).mean())
period = float(max(np.linspace(.94 * period, 1.06 * period, 241), key=fit))
print(f'beat refined to {period:.4f}s ({60 / period:.1f} bpm)')
npre = max(1, int(round(min(a.pre, drop - .3) / period))); start = drop - npre * period
loud = tt[rms > rms.max() * .05]; song_end = float(loud.max()) if len(loud) else dur
if a.end: end = min(a.end, dur)
else:
    end = drop + round((a.length - npre * period) / period) * period
    if end > song_end or song_end - end < 4: end = song_end
N = int(round((end - start) * FPS)); D = N / FPS
grid = [round(k * period, 4) for k in range(int((D - .05) / period) + 1)]

af = f'atrim=start={start:.4f}:duration={D:.4f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.06,afade=t=out:st={D - .7:.3f}:d=0.7'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.song, '-af', af, '-ar', '48000', 'work/seg.wav'], check=True)
ys, _ = librosa.load('work/seg.wav', sr=22050)
if np.abs(ys).max() < .01: sys.exit('ERROR: trimmed audio is silent')
Sp = np.abs(librosa.stft(ys, n_fft=2048, hop_length=735)); fq = librosa.fft_frequencies(sr=22050, n_fft=2048)
def flux(m):
    e = np.log1p(Sp[m].sum(0)); d = np.maximum(0, np.diff(e, prepend=e[0])); return np.clip(d / (np.percentile(d, 97) + 1e-9), 0, 1)
def peaks(env):
    out = []
    for i in range(1, len(env) - 1):
        if env[i] >= .3 and env[i] >= env[i - 1] and env[i] > env[i + 1]:
            if out and i - out[-1] < 6:
                if env[i] > env[out[-1]]: out[-1] = i
            else: out.append(i)
    return [round(i / FPS, 3) for i in out]
kick, snare = flux(fq < 150), flux((fq > 1800) & (fq < 8000)); kp = kick.copy()
for i in range(1, len(kp)): kp[i] = max(kp[i], kp[i - 1] * .72)
KT, ST = peaks(kick), peaks(snare)

dr = drop - start; gs = (gap[0] - start) if gap else dr
lo_seg = Sp[fq < 150].sum(0)
def beat_energy(j):
    a_, b_ = int(grid[j] * FPS), int((grid[j + 1] if j + 1 < len(grid) else D) * FPS); return float(lo_seg[a_:max(b_, a_ + 1)].mean())
post = [beat_energy(j) for j in range(npre, len(grid))]; med = float(np.median(post[:16])) if post else 0
ib = max(i for i, g in enumerate(grid) if g <= gs + 1e-6); j, first, miss = ib - 1, ib, 0
while j >= 0:
    if beat_energy(j) >= .65 * med: first, miss = j, 0
    else:
        miss += 1
        if miss >= 2: break
    j -= 1
build_i = first if first < ib else max(0, ib - 4)
outro_i = next((j for j in range(npre + 8, len(grid) - 1) if beat_energy(j) < .55 * med and beat_energy(j + 1) < .55 * med), len(grid) - 1)
outro = grid[outro_i] if outro_i < len(grid) - 1 else max(D - 1.5, grid[-1])

json.dump(dict(song=os.path.abspath(a.song), start=round(start, 4), end=round(start + D, 4), duration=D, period=period,
               tempo=float(np.atleast_1d(tempo)[0]), grid=grid, drop=round(dr, 4), drop_index=npre,
               gap=[round(gap[0] - start, 4), round(dr, 4)] if gap else None, build_start=grid[build_i], build_index=build_i,
               outro_start=round(outro, 4), outro_index=outro_i, kicks=KT, snares=ST, kick_env=[round(float(x), 3) for x in kp],
               wav=os.path.abspath('work/seg.wav')), open('work/audio.json', 'w'))
print(f'window {start:.2f}s to {start + D:.2f}s of the song = {D:.2f}s reel, {len(grid)} beats')
print(f'build_index {build_i} ({grid[build_i]:.2f}s)  drop_index {npre} ({dr:.2f}s)' + (f'  silence gap from {gap[0] - start:.2f}s' if gap else '')
      + f'  outro_index {outro_i} ({outro:.2f}s)')
print('beats:', ' '.join(f'{i}:{g:.2f}' for i, g in enumerate(grid)))
print('wrote work/audio.json and work/seg.wav')
