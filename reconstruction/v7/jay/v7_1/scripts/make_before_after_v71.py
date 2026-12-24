"""make_before_after_v71.py - v1 final (before) vs v7.1 final (after) comparison sheets (PIL/numpy).
Uses the framed renders of both states + original references (padded QA canvas, same calibrated cameras).
Outputs in <v71>/comparisons/before_after/:
  <view>_before_after.png        REFERENCE | v1 BEFORE (clay) | v7.1 AFTER (clay)   (framed canvas)
  before_after_4view.png         4 view columns x rows: reference / before clay / after clay / before silhouette / after silhouette
  before_after_silhouette_pair.png  before vs after silhouette overlays (framed)
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = Path(__file__).resolve().parent
def find_root(p):
    p = Path(p).resolve()
    for q in [p] + list(p.parents):
        if (q / 'references' / 'views' / 'jay').exists(): return q
    raise RuntimeError('root')
ROOT = find_root(HERE); JAY = HERE.parent
REFS = ROOT / 'references/views/jay'; BEFORE = JAY / 'renders/s0_v1_final'; AFTER = JAY / 'renders/final'
OUT = JAY / 'comparisons/before_after'; OUT.mkdir(parents=True, exist_ok=True)
VIEWS = ['front', 'threequarter', 'side', 'back']; TITLES = {'front': 'FRONT', 'threequarter': 'THREE-QUARTER', 'side': 'SIDE (profile)', 'back': 'BACK'}
def font(size, bold=False):
    for p in (['C:/Windows/Fonts/segoeuib.ttf'] if bold else ['C:/Windows/Fonts/segoeui.ttf']):
        try: return ImageFont.truetype(p, size)
        except Exception: pass
    return ImageFont.load_default()
def dilate(m, n=1):
    out = m.copy()
    for _ in range(n):
        p = np.pad(out, 1, mode='constant', constant_values=False); out = p[1:-1,1:-1]|p[:-2,1:-1]|p[2:,1:-1]|p[1:-1,:-2]|p[1:-1,2:]|p[:-2,:-2]|p[:-2,2:]|p[2:,:-2]|p[2:,2:]
    return out
def erode(m, n=1): return ~dilate(~m, n)
def ref_panel(view, HP):
    ref = Image.open(REFS / ('ref_head_%s.png' % view)).convert('RGB'); W, H = ref.size
    im = Image.new('RGB', (W, HP), (33, 35, 40)); d = ImageDraw.Draw(im)
    for y in range(0, HP, 8): d.line([(0, y), (W, y)], fill=(35, 37, 42))
    im.paste(ref, (0, 0))
    for x in range(0, W, 22): d.line([(x, H), (x + 11, H)], fill=(255, 210, 70), width=2)
    return im, ref
def sil(view, HP, H, tag, rdir):
    base, ref = ref_panel(view, HP); W = ref.size[0]
    a = Image.open(rdir / ('%s_%s_framed_alpha.png' % (tag, view))).convert('RGBA').split()[3]
    A = np.asarray(a).astype(np.float32) / 255.0; mask = A >= 0.5
    b = np.asarray(base).astype(np.float32); b[mask] = b[mask] * 0.6 + np.array([0, 229, 255], np.float32) * 0.4
    b[dilate(mask, 1) & ~mask] = (255, 0, 190); b[mask & ~erode(mask, 1)] = (70, 245, 255)
    im = Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for x in range(0, W, 22): d.line([(x, H), (x + 11, H)], fill=(255, 210, 70), width=2)
    return im
rows_by_view = {v: {} for v in VIEWS}
for view in VIEWS:
    ref = Image.open(REFS / ('ref_head_%s.png' % view)).convert('RGB'); W, H = ref.size; PB = 200; HP = H + PB
    rp, _ = ref_panel(view, HP)
    before = Image.open(BEFORE / ('jay_v71_s0_v1final_%s_framed.png' % view)).convert('RGB')
    after = Image.open(AFTER / ('jay_v71_final_%s_framed.png' % view)).convert('RGB')
    sb = sil(view, HP, H, 'jay_v71_s0_v1final', BEFORE); sa = sil(view, HP, H, 'jay_v71_final', AFTER)
    rows_by_view[view] = {'ref': rp, 'before': before, 'after': after, 'sil_before': sb, 'sil_after': sa}
    # per-view before/after sheet
    gap = 10; im = Image.new('RGB', (W * 3 + gap * 2, HP + 34), (10, 11, 13)); im.paste(rp, (0, 34)); im.paste(before, (W + gap, 34)); im.paste(after, (2 * (W + gap), 34)); d = ImageDraw.Draw(im)
    for i, (lab, col) in enumerate([('ORIGINAL REFERENCE', (236, 238, 242)), ('v1 BEFORE  (jay_head_blockout_v1.blend)', (255, 190, 90)), ('v7.1 AFTER  (jay_head_blockout_v7_1.blend)', (0, 229, 255))]):
        x = i * (W + gap); d.rectangle([x, 0, x + W, 31], fill=(18, 20, 24)); d.text((x + 8, 8), '%s  |  %s' % (TITLES[view], lab), font=font(15, True), fill=col)
    im.save(OUT / ('%s_before_after.png' % view))
# 4-view sheets
def sheet(keys, labels, colors, fname, title):
    colw = max(rows_by_view[v][keys[0]].size[0] for v in VIEWS); gap = 10; rows = len(keys)
    rowh = [max(rows_by_view[v][k].size[1] for v in VIEWS) for k in keys]
    Wt = 16 * 2 + 4 * colw + 3 * gap; Ht = 54 + sum(rowh) + rows * 30 + 16
    im = Image.new('RGB', (Wt, Ht), (10, 11, 13)); d = ImageDraw.Draw(im); d.rectangle([0, 0, Wt, 46], fill=(24, 27, 33)); d.rectangle([0, 0, 5, 46], fill=(0, 229, 255))
    d.text((18, 10), title, font=font(22, True), fill=(236, 238, 242)); y = 54
    for r, k in enumerate(keys):
        for c, v in enumerate(VIEWS):
            p = rows_by_view[v][k]; x = 16 + c * (colw + gap) + (colw - p.size[0]) // 2; im.paste(p, (x, y))
        y += rowh[r]; d.rectangle([16, y + 4, Wt - 16, y + 28], fill=(18, 20, 24))
        for c, v in enumerate(VIEWS): d.text((16 + c * (colw + gap) + 8, y + 7), labels[r] + ' | ' + TITLES[v], font=font(13, True), fill=colors[r])
        y += 30
    im.save(OUT / fname); print('WROTE', fname, im.size)
sheet(['before', 'after', 'sil_before', 'sil_after'], ['BEFORE (v1 final) - clay', 'AFTER (v7.1 final) - clay', 'BEFORE silhouette overlay', 'AFTER silhouette overlay'], [(255, 190, 90), (0, 229, 255), (255, 190, 90), (0, 229, 255)], 'before_after_4view.png', 'v1 BEFORE vs v7.1 AFTER - calibrated framed comparisons')
sheet(['sil_before', 'sil_after'], ['BEFORE silhouette (v1 final)', 'AFTER silhouette (v7.1 final)'], [(255, 190, 90), (0, 229, 255)], 'before_after_silhouette_pair.png', 'silhouette overlays: v1 BEFORE vs v7.1 AFTER')
