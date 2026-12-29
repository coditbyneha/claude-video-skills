#!/usr/bin/env python3
"""reel.py - voice captions + Instagram Reel export in one fixed house style.
  transcribe VIDEO               phrase timings + Whisper text -> reel_work/segs.json
  redo LANG S-E [S-E ...]        re-decode windows (LANG hi|en) to check mixed-language parts
  captions captions.json OUT.srt timed captions -> OUT.srt (editable) + reel_work/captions.ass
  srt2ass EDITED.srt             user-edited .srt -> reel_work/captions.ass (keeps its timing)
  check VIDEO T1 [T2 ...]        graded stills with captions -> reel_work/check.jpg
  render VIDEO OUT.mp4           grade + captions + clean audio -> 1080x1920 Reel, then verify
"""
import json, os, re, subprocess as sp, sys, wave
import numpy as np

W, SR = "reel_work", 16000
os.makedirs(W, exist_ok=True)
MODEL = f"{W}/sherpa-onnx-whisper-turbo/"
URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-turbo.tar.bz2"
STYLE = "Style: Cap,Poppins,88,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0.5,0,1,3.5,2,5,80,80,0,1"
TAG = r"{\an5\pos(540,1290)\blur2.5\fad(80,80)\fscx94\fscy94\t(0,120,\fscx100\fscy100)}"
GRADE = ("scale=1080:1920:force_original_aspect_ratio=increase:flags=bicubic,crop=1080:1920,hqdn3d=1.5:1.5:4:4,"
         "eq=gamma=1.15:contrast=1.06:saturation=0.97,curves=master='0/0 0.06/0.035 0.25/0.29 0.5/0.55 0.8/0.84 1/0.97',"
         "colorbalance=rs=-0.015:bs=0.02:rm=0.035:bm=-0.025:rh=0.015:bh=-0.015,vignette=angle=PI/6,unsharp=5:5:0.5:5:5:0")
ENC = "-c:v libx264 -preset veryfast -crf 18 -profile:v high -pix_fmt yuv420p -c:a aac -b:a 192k -ar 48000 -movflags +faststart"


def run(cmd):
    return sp.run(cmd, shell=True, capture_output=True, text=True)


def audio(video=None):
    if video:
        run(f'ffmpeg -v error -y -i "{video}" -vn -ac 1 -ar {SR} {W}/audio.wav')
    if not os.path.exists(f"{W}/audio.wav"):
        sys.exit("reel_work/audio.wav missing: run `transcribe VIDEO` first")
    w = wave.open(f"{W}/audio.wav")
    return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


_m = {}


def decode(x, lang, long=False):
    """Whisper large-v3-turbo via sherpa-onnx (GitHub release); REEL_ENGINE=fw uses faster-whisper (huggingface.co)."""
    if os.environ.get("REEL_ENGINE") == "fw":
        if "fw" not in _m:
            from faster_whisper import WhisperModel
            _m["fw"] = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8")
        segs, info = _m["fw"].transcribe(x, language=lang or None, beam_size=5,
                                         condition_on_previous_text=False, without_timestamps=True)
        return "".join(s.text for s in segs).strip(), info.language
    import sherpa_onnx
    if not os.path.exists(MODEL + "turbo-encoder.int8.onnx"):
        r = run(f"cd {W} && curl -sSfL -o m.tar.bz2 {URL} && tar -xjf m.tar.bz2 && rm m.tar.bz2")
        if r.returncode:
            sys.exit("MODEL DOWNLOAD FAILED (see SKILL.md step 2): " + r.stderr[-300:])
    if lang not in _m:
        _m[lang] = sherpa_onnx.OfflineRecognizer.from_whisper(
            encoder=MODEL + "turbo-encoder.int8.onnx", decoder=MODEL + "turbo-decoder.int8.onnx",
            tokens=MODEL + "turbo-tokens.txt", language=lang, task="transcribe", num_threads=os.cpu_count() or 2)
    st = _m[lang].create_stream()
    if long:
        try:
            st.set_option("max_tokens_per_second", "40")
        except Exception:
            pass
    st.accept_waveform(SR, x)
    _m[lang].decode_stream(st)
    return st.result.text.strip(), (getattr(st.result, "lang", "") or "").strip("<|>")


def phrases(a):  # speech phrases from the voice (silero VAD bundled with faster-whisper)
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    segs = []
    for v in get_speech_timestamps(a, VadOptions(min_silence_duration_ms=350, speech_pad_ms=150, max_speech_duration_s=12)):
        s = [v["start"] / SR, v["end"] / SR]
        if segs and s[0] - segs[-1][1] < 0.5 and min(s[1] - s[0], segs[-1][1] - segs[-1][0]) < 1.2 and s[1] - segs[-1][0] <= 12:
            segs[-1][1] = s[1]
        else:
            segs.append(s)
    return segs


def noise_floor(a):  # room noise level in the longest pause between phrases, for the denoiser
    sg = phrases(a)
    gaps = [(0.0, sg[0][0])] + [(x[1], y[0]) for x, y in zip(sg, sg[1:])] if sg else []
    if gaps:
        s, e = max(gaps, key=lambda g: g[1] - g[0])
        if e - s >= 0.4:
            x = a[int((s + .05) * SR): int((e - .05) * SR)]
            return float(np.clip(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9), -50, -30))
    return -45.0


def transcribe(video):
    a = audio(video)
    segs = phrases(a)
    text, lang = decode(a[: 28 * SR], "")
    lang = lang or "en"
    print("detected:", lang, "|", text, flush=True)
    out = []
    for s, e in segs:
        t = decode(a[int(s * SR): int(e * SR)], lang)[0]
        out.append({"start": round(s, 2), "end": round(e, 2), "text": t})
        print(f"{s:6.2f}-{e:6.2f} {t}", flush=True)
    json.dump({"lang": lang, "segments": out}, open(f"{W}/segs.json", "w"), ensure_ascii=False, indent=0)


def redo(lang, *wins):
    a = audio()
    for w in wins:
        s, e = map(float, w.split("-"))
        print(lang, w, "|", decode(a[int(s * SR): int(e * SR)], lang, long=True)[0], flush=True)


def ts(t, sep):
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",") if sep == "," else f"{h}:{m:02d}:{s:05.2f}"


def ass(ev):
    with open(f"{W}/captions.ass", "w") as f:
        f.write("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n"
                "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
                "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
                f"Alignment, MarginL, MarginR, MarginV, Encoding\n{STYLE}\n\n[Events]\n"
                "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
        for s, e, t in ev:
            f.write(f"Dialogue: 0,{ts(s, '.')},{ts(e, '.')},Cap,,0,0,0,,{TAG}{t}\n")


def captions(cj, srt):
    a = audio()
    env = np.sqrt(np.convolve(np.pad(a, (160, 160)) ** 2, np.ones(320) / 320, "valid")[::160])
    env = np.convolve(env, np.ones(3) / 3, "same")

    def snap(t):  # move a chunk boundary to the quietest 10 ms within +-0.25 s
        i0 = max(0, int((t - .25) * 100))
        return (i0 + int(np.argmin(env[i0: int((t + .25) * 100)]))) / 100

    ev = []
    for g in json.load(open(cj))["segments"]:
        s, e, ch = g["start"], g["end"], g["chunks"]
        if g.get("anchors"):
            b = g["anchors"]
        else:
            n = np.array([len(re.sub(r"\W", "", c)) or 1 for c in ch])
            b = list(s + np.cumsum(n)[:-1] / n.sum() * (e - s))
        b = [s] + [snap(x) for x in b] + [e]
        ev += [[b[i], b[i + 1], ch[i]] for i in range(len(ch))]
    for i, x in enumerate(ev):  # hold through short pauses, else clear 0.3 s after speech
        nxt = ev[i + 1][0] if i + 1 < len(ev) else 1e9
        x[1] = nxt if nxt - x[1] < 0.7 else x[1] + 0.3
    with open(srt, "w") as f:
        for i, (s, e, t) in enumerate(ev, 1):
            f.write(f"{i}\n{ts(s, ',')} --> {ts(e, ',')}\n{t}\n\n")
    ass(ev)
    print(len(ev), "captions ->", srt)


def srt2ass(srt):
    ev = []
    for b in re.split(r"\n\s*\n", open(srt, encoding="utf-8-sig").read().strip()):
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)[^\n]*\n(.*)", b, re.S)
        if m:
            g = [int(x) for x in m.groups()[:8]]
            ev.append([g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000,
                       " ".join(m.group(9).split())])
    ass(ev)
    print(len(ev), "captions from", srt)


def font():
    if "Poppins-Bold" not in run("fc-list").stdout:
        print("WARNING: Poppins Bold is not installed; captions fall back to another font. Tell the user.")


def check(video, *times):
    font()
    for i, t in enumerate(times):
        run(f'ffmpeg -v error -y -ss {t} -copyts -i "{video}" -vf "{GRADE},subtitles={W}/captions.ass,scale=270:-2" '
            f'-frames:v 1 {W}/c{i}.jpg')
    ins = " ".join(f"-i {W}/c{i}.jpg" for i in range(len(times)))
    run(f"ffmpeg -v error -y {ins} -filter_complex hstack={len(times)} {W}/check.jpg" if len(times) > 1
        else f"cp {W}/c0.jpg {W}/check.jpg")
    print(f"{W}/check.jpg")


def render(video, out):
    font()
    if re.search(r"arib-std-b67|smpte2084", run(f'ffprobe -v error -select_streams v:0 -show_entries '
                                                 f'stream=color_transfer -of csv=p=0 "{video}"').stdout):
        print("WARNING: HDR source - colours may look flat. Tell the user to record in SDR next time.")
    nf = noise_floor(audio(video))
    af = f"highpass=f=80,afftdn=nr=10:nf={nf:.0f}:tn=1"
    r = run(f'ffmpeg -v info -i "{video}" -vn -af "{af},loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json" -f null -')
    j = json.loads(re.findall(r"\{[^{}]*\}", r.stderr)[-1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    r = run(f'ffmpeg -y -v error -i "{video}" -vf "{GRADE},subtitles={W}/captions.ass" -af "{af},{ln},aresample=48000" '
            f'{ENC} "{out}"')
    if r.returncode:
        sys.exit("ENCODE FAILED: " + r.stderr[-500:])
    dur = lambda f: float(run(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{f}"').stdout)
    wh = run(f'ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "{out}"').stdout.strip()
    lu = re.search(r"Input Integrated:\s*(-?[\d.]+)",
                   run(f'ffmpeg -v info -i "{out}" -vn -af loudnorm=print_format=summary -f null -').stderr).group(1)
    print(f"OK {out}: {wh}, {dur(out):.2f}s (source {dur(video):.2f}s), {lu} LUFS, "
          f"{os.path.getsize(out) / 1e6:.1f} MB, noise floor {nf:.0f} dB")


if __name__ == "__main__":
    cmd, *args = sys.argv[1:] or ["help"]
    fns = {"transcribe": transcribe, "redo": redo, "captions": captions, "srt2ass": srt2ass, "check": check, "render": render}
    if cmd not in fns:
        sys.exit(__doc__)
    fns[cmd](*args)
