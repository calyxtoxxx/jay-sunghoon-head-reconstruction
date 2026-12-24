"""silhouette_profile.py - objective profile-silhouette diagnostics (venv python, PIL/numpy).
Compares, row by row in the calibrated SIDE view, the reference image's foreground edge (max u of
non-background pixels = the visible profile contour) with the sculpt alpha silhouette edge.
Rows v<400 are dominated by hair in the reference and are reported for information only.
Usage: python silhouette_profile.py <alpha_framed.png> <tag_for_left_alpha_native.png> [--rows 400,700,5]"""
import sys, numpy as np
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent
def find_root(p):
    p = Path(p).resolve()
    for q in [p] + list(p.parents):
        if (q / 'references' / 'views' / 'jay').exists(): return q
    raise RuntimeError('root')
ROOT = find_root(HERE)
refp = ROOT / 'references/views/jay/ref_head_side.png'
alpha_framed = sys.argv[1] if len(sys.argv) > 1 else ''
alpha_native = sys.argv[2] if len(sys.argv) > 2 else ''
ref = np.asarray(Image.open(refp).convert('RGB')).astype(np.float32); H, W = ref.shape[:2]
bg = np.median(ref[8:40, 660:725].reshape(-1, 3), axis=0)
dist = np.sqrt(((ref - bg) ** 2).sum(axis=2))
fg = dist > 28
# clean: require a run of >=3 foreground pixels going left from the edge (avoid noise)
def ref_umax(row, y):
    xs = np.where(fg[y])[0]; xs = xs[xs > 40]
    if len(xs) == 0: return None
    # largest x with at least 3 consecutive fg pixels ending there
    run = 0; best = None
    for x in range(W - 1, 40, -1):
        if fg[y, x]: run += 1
        else: run = 0
        if run >= 3: best = x; break
    return best
A = np.asarray(Image.open(alpha_native).convert('RGBA').split()[3]) if alpha_native else None
print('bg', bg.round(1).tolist(), 'alpha', alpha_native)
print('v | ref_umax | sculpt_umax | ref-sculpt(px, + = sculpt behind reference)')
rows = range(400, 700, 6)
tot = []
for v in rows:
    ru = ref_umax(None, v); su = None
    if A is not None:
        xs = np.where(A[v] >= 128)[0]
        su = int(xs.max()) if len(xs) else None
    if ru is None or su is None: continue
    d = ru - su; tot.append(d)
    print('%3d | %4d | %4d | %+4d   (%+.1f mm)' % (v, ru, su, d, d * 0.378))
tot = np.array(tot)
print('ALL_ROWS mean_abs_px %.1f  max_behind(px) %d  max_ahead(px) %d' % (np.abs(tot).mean(), tot.max(), tot.min()))
face = np.array([abs(d) for v, d in zip(rows, tot) if 400 <= v <= 672]); fb = np.array([d for v, d in zip(rows, tot) if 400 <= v <= 672])
print('FACE_BAND rows400-672 mean_abs_px %.1f  rms_px %.1f  max_behind_px %d (%.1f mm)  max_ahead_px %d (%.1f mm)' % (np.abs(face).mean(), np.sqrt((face**2).mean()), fb.max(), fb.max()*0.378, fb.min(), fb.min()*0.378))
