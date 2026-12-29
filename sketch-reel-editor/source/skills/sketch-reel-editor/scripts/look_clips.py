#!/usr/bin/env python3
"""Look at clips cheaply.
  python3 look_clips.py overview clip1.mp4 clip2.mp4 ...   -> table + work/overview.jpg (6 frames per clip, one row each)
  python3 look_clips.py strip clip.mp4 START END STEP      -> work/strip.jpg (a frame every STEP seconds, labelled)"""
import json, os, subprocess, sys
import numpy as np, cv2
os.makedirs('work', exist_ok=True)

def info(f):
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries',
        'format=duration:stream=codec_type,width,height,r_frame_rate:stream_side_data=rotation', '-of', 'json', f]))
    v = next(s for s in j['streams'] if s.get('codec_type') == 'video'); w, h = v['width'], v['height']
    rot = next((int(sd.get('rotation', 0) or 0) for sd in v.get('side_data_list', []) or [] if 'rotation' in sd), 0)
    if abs(rot) % 180 == 90: w, h = h, w
    n, d = v['r_frame_rate'].split('/')
    return float(j['format']['duration']), w, h, float(n) / float(d)

def grab(f, t, size):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', f, '-frames:v', '1', '-vf',
                        f'scale={size}:{size}:force_original_aspect_ratio=decrease', '-f', 'image2pipe', '-vcodec', 'png', '-'],
                       capture_output=True).stdout
    im = cv2.imdecode(np.frombuffer(b, np.uint8), 1)
    return im if im is not None else np.zeros((size, size, 3), np.uint8)

def cell(im, c, label):
    h, w = im.shape[:2]; s = c / max(h, w); im = cv2.resize(im, (max(1, int(w * s)), max(1, int(h * s))))
    out = np.zeros((c, c, 3), np.uint8); y, x = (c - im.shape[0]) // 2, (c - im.shape[1]) // 2
    out[y:y + im.shape[0], x:x + im.shape[1]] = im; cv2.putText(out, label, (3, c - 6), 0, .42, (0, 255, 255), 1)
    return out

if sys.argv[1] == 'overview':
    rows = []
    for i, f in enumerate(sys.argv[2:]):
        d, w, h, fps = info(f)
        print(f'#{i + 1} {os.path.basename(f)}  {d:.1f}s  {w}x{h}  {"landscape" if w > h else "portrait"}  {fps:.2f}fps')
        rows.append(np.hstack([cell(grab(f, d * (k + .5) / 6, 320), 200, f'#{i + 1} {d * (k + .5) / 6:.1f}s') for k in range(6)]))
    cv2.imwrite('work/overview.jpg', np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 78]); print('wrote work/overview.jpg')
else:
    f, a, z, st = sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
    cells = [cell(grab(f, t, 240), 150, f'{t:.2f}') for t in np.arange(a, z + 1e-6, st)]
    while len(cells) % 8: cells.append(np.zeros_like(cells[0]))
    cv2.imwrite('work/strip.jpg', np.vstack([np.hstack(cells[i:i + 8]) for i in range(0, len(cells), 8)]), [cv2.IMWRITE_JPEG_QUALITY, 78])
    print('wrote work/strip.jpg')
