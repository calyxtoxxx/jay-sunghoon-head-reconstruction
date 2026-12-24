"""make_compare_v7_1.py - framed reference/silhouette comparison sheets (QA framing fix, v7.1).

Run with the PIL+numpy venv python:
  python make_compare_v7_1.py --stage s1_profile --render-dir DIR --tag TAG [--out v7_1/comparisons]

Works on the PADDED QA-frame renders produced by render_v7_1.py:
  <tag>_<view>_framed.png / _framed_alpha.png (W x (H+pad)), <tag>_<view>.png (native)
Reference crop H rows sit at the TOP of the framed canvas at the SAME pixel grid (same ortho
scale / principal point); the extra pad_bottom rows contain only sculpt geometry (the neck base
/ shoulder shelf that lies below the original reference crop).  No per-view resizing.

Outputs in <out>/<stage>/:
  <view>_side_by_side_framed.png, <view>_overlay50_framed.png, <view>_silhouette_framed.png
  <stage>_compare_4view_framed.png      4 cols x 3 rows (side-by-side / 50% overlay / silhouette)
  <stage>_silhouette_4view_framed.png   1 row of framed silhouette overlays
  framing_metrics.json                  mask bbox / margins / bottom-boundary contact per view
"""
import argparse, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
def find_root(p):
    p = Path(p).resolve()
    for q in [p] + list(p.parents):
        if (q / 'references' / 'views' / 'jay').exists(): return q
    raise RuntimeError('repo root not found')
ROOT = find_root(HERE); JAY = HERE.parent
DEFAULT_REFS = ROOT / 'references' / 'views' / 'jay'
DEFAULT_OUT = JAY / 'comparisons'
VIEW_ORDER = ['front', 'threequarter', 'side', 'back']
TITLES = {'front': 'FRONT', 'threequarter': 'THREE-QUARTER', 'side': 'SIDE (profile)', 'back': 'BACK'}

BG = (10, 11, 13); BAR = (18, 20, 24); HDR = (24, 27, 33); TXT = (236, 238, 242); DIM = (152, 158, 168)
FOOT_TXT = (206, 211, 221); CYAN = (0, 229, 255); CYAN_EDGE = (70, 245, 255); MAGENTA = (255, 0, 190)
BEYOND_BG = (33, 35, 40); BEYOND_LINE = (58, 62, 70)
FONT_BOLD = ['C:/Windows/Fonts/segoeuib.ttf', 'C:/Windows/Fonts/arialbd.ttf']
FONT_REG = ['C:/Windows/Fonts/segoeui.ttf', 'C:/Windows/Fonts/arial.ttf']
_FC = {}
def font(size, bold=False):
    key = (size, bold)
    if key not in _FC:
        f = None
        for p in (FONT_BOLD if bold else FONT_REG):
            try: f = ImageFont.truetype(p, size); break
            except Exception: pass
        _FC[key] = f or ImageFont.load_default()
    return _FC[key]

def text_size(d, s, f):
    b = d.textbbox((0, 0), s, font=f); return b[2] - b[0], b[3] - b[1]

def dilate(m, n=1):
    out = m.copy()
    for _ in range(n):
        p = np.pad(out, 1, mode='constant', constant_values=False)
        out = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:] | p[:-2, :-2] | p[:-2, 2:] | p[2:, :-2] | p[2:, 2:]
    return out

def erode(m, n=1):
    return ~dilate(~m, n)

def beyond_panel(W, HP):
    """Neutral placeholder for the canvas rows below the original reference crop (no invented reference)."""
    im = Image.new('RGB', (W, HP), BEYOND_BG); d = ImageDraw.Draw(im)
    for y in range(0, HP, 8):
        d.line([(0, y), (W, y)], fill=(35, 37, 42), width=1)
    return im

def padded_reference(ref, HP):
    W, H = ref.size; im = beyond_panel(W, HP); im.paste(ref.convert('RGB'), (0, 0)); d = ImageDraw.Draw(im)
    # dashed reference-crop boundary
    for x in range(0, W, 22): d.line([(x, H), (x + 11, H)], fill=(255, 210, 70), width=2)
    lab = 'original reference crop ends here (row %d) - rows below are sculpt-only (no reference pixels)' % H
    f = font(13, True); tw, th = text_size(d, lab, f)
    d.rectangle([10, H + 8, 10 + tw + 14, H + 8 + th + 10], fill=(18, 20, 24)); d.text((17, H + 12), lab, font=f, fill=(255, 214, 92))
    return im

def silhouette_overlay(padded_ref, alpha_f, HP, H):
    base = np.asarray(padded_ref).astype(np.float32)
    A = np.asarray(alpha_f.split()[3]).astype(np.float32) / 255.0
    mask = A >= 0.5
    out = base.copy()
    out[mask] = out[mask] * (1 - 0.40) + np.array(CYAN, np.float32) * 0.40
    inner = mask & ~erode(mask, 1)
    outer = dilate(mask, 1) & ~mask
    out[outer] = MAGENTA
    out[inner] = CYAN_EDGE
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for x in range(0, im.size[0], 22): d.line([(x, H), (x + 11, H)], fill=(255, 210, 70), width=2)
    return im, mask

def compose(panels, captions, col_w, pad=14, gap=10, top_h=50, cap_h=30):
    """Lay panels out in columns: panels[row][col]."""
    rows = len(panels); cols = len(panels[0])
    heights = [max(p.size[1] for p in panels[r]) for r in range(rows)]
    W = pad * 2 + cols * col_w + (cols - 1) * gap
    H = top_h + sum(heights) + rows * (cap_h + gap) + pad
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, top_h], fill=HDR); d.rectangle([0, 0, 5, top_h], fill=CYAN)
    d.text((18, 12), captions['title'], font=font(24, True), fill=TXT)
    tw, th = text_size(d, captions['sub'], font(14, False)); d.text((W - tw - 18, 17), captions['sub'], font=font(14, False), fill=DIM)
    y = top_h
    for r in range(rows):
        for c in range(cols):
            p = panels[r][c]; x = pad + c * (col_w + gap) + (col_w - p.size[0]) // 2
            d.rectangle([x - 1, y - 1, x + p.size[0], y + p.size[1]], outline=(70, 76, 86), width=1)
            im.paste(p, (x, y))
        y += heights[r]
        d.rectangle([pad, y + 4, W - pad, y + cap_h - 2], fill=BAR)
        for c in range(cols):
            lab = captions['rows'][r][c]; x = pad + c * (col_w + gap) + 10
            d.text((x, y + 8), lab, font=font(15, True), fill=TXT)
        d.text((W - pad - 330, y + 9), captions['foot'][r], font=font(12, False), fill=FOOT_TXT)
        y += cap_h + gap
    return im

def main():
    ap = argparse.ArgumentParser(prog='make_compare_v7_1.py')
    ap.add_argument('--stage', required=True); ap.add_argument('--render-dir', required=True); ap.add_argument('--tag', required=True)
    ap.add_argument('--out', default=str(DEFAULT_OUT)); ap.add_argument('--views', default=','.join(VIEW_ORDER)); ap.add_argument('--refs-dir', default=str(DEFAULT_REFS))
    ap.add_argument('--title', default=''); ap.add_argument('--pad-bottom', type=int, default=200)
    a = ap.parse_args(); views = [v for v in VIEW_ORDER if v in a.views.split(',')]
    rdir = Path(a.render_dir).resolve(); refs = Path(a.refs_dir).resolve(); out = Path(a.out).resolve() / a.stage; out.mkdir(parents=True, exist_ok=True)
    fmeta = {}
    fp = rdir / ('framing_%s.json' % a.tag)
    if fp.exists(): fmeta = json.loads(fp.read_text()).get('views', {})
    metrics = {'stage': a.stage, 'tag': a.tag, 'framing_fix': 'padded bottom canvas; same calibrated camera scale/principal point; reference crop anchored top-left', 'views': {}}
    trio = {v: {} for v in views}
    for view in views:
        ref = Image.open(refs / ('ref_head_%s.png' % view)).convert('RGB'); W, H = ref.size
        clay = Image.open(rdir / ('%s_%s_framed.png' % (a.tag, view))).convert('RGB')
        alpha = Image.open(rdir / ('%s_%s_framed_alpha.png' % (a.tag, view))).convert('RGBA')
        PB = int(fmeta.get(view, {}).get('pad_bottom_px', a.pad_bottom)); HP = H + PB
        if clay.size != (W, HP) or alpha.size != (W, HP): raise SystemExit('framed render size mismatch for %s: clay %s alpha %s expected %s' % (view, clay.size, alpha.size, (W, HP)))
        pref = padded_reference(ref, HP)
        # 1 side by side
        sbs = Image.new('RGB', (W * 2 + 10, HP), (10, 11, 13)); sbs.paste(pref, (0, 0)); sbs.paste(clay, (W + 10, 0)); d = ImageDraw.Draw(sbs)
        d.rectangle([W + 10, 0, W + 10 + 220, 26], fill=(18, 20, 24)); d.text((W + 18, 5), 'SCULPT - calibrated camera', font=font(13, True), fill=CYAN)
        d.rectangle([0, 0, 150, 26], fill=(18, 20, 24)); d.text((8, 5), 'ORIGINAL REFERENCE', font=font(13, True), fill=TXT)
        sbs.save(out / ('%s_side_by_side_framed.png' % view))
        # 2 overlay 50 (valid only in reference rows)
        arr_r = np.asarray(ref).astype(np.float32); arr_c = np.asarray(clay).astype(np.float32)
        ov = np.zeros((HP, W, 3), np.float32); ov[:H] = 0.5 * arr_r + 0.5 * arr_c[:H]; ov[H:] = arr_c[H:] * 0.62
        ovim = Image.fromarray(np.clip(ov, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(ovim)
        for x in range(0, W, 22): d.line([(x, H), (x + 11, H)], fill=(255, 210, 70), width=2)
        ovim.save(out / ('%s_overlay50_framed.png' % view))
        # 3 silhouette overlay
        sil, mask = silhouette_overlay(pref, alpha, HP, H)
        sil.save(out / ('%s_silhouette_framed.png' % view))
        ys, xs = np.where(mask); m = {'ref_w': W, 'ref_h': H, 'canvas_w': W, 'canvas_h': HP, 'pad_bottom_px': PB,
             'mask_bbox_xyxy_exclusive': [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], 'mask_area_px': int(mask.sum()),
             'mask_px_in_ref_crop': int(mask[:H].sum()), 'mask_px_below_ref_crop': int(mask[H:].sum()),
             'bottom_margin_px': int(HP - (ys.max() + 1)), 'top_margin_px': int(ys.min()), 'left_margin_px': int(xs.min()), 'right_margin_px': int(W - (xs.max() + 1)),
             'touches_canvas_edge': bool(ys.min() == 0 or ys.max() == HP - 1 or xs.min() == 0 or xs.max() == W - 1),
             'xtent_below_ref_crop_px': int(max(0, (ys.max() + 1) - H))}
        metrics['views'][view] = m
        trio[view] = {'sbs': sbs, 'ov': ovim, 'sil': sil}
        print('FRAMED', view, json.dumps(m))
    sub = 'calibrated ortho | same scale & principal point as reference | padded bottom rows = sculpt-only (neck base below the reference crop)'
    title = (a.title + ' - ' if a.title else '') + 'stage ' + a.stage + ' | framing-corrected comparisons'
    rows = [['SIDE BY SIDE | %s' % TITLES[v] for v in views], ['50%% OVERLAY | %s (reference rows only)' % TITLES[v] for v in views], ['SILHOUETTE OVERLAY | %s' % TITLES[v] for v in views]]
    foot = ['reference | sculpt (padded QA canvas)', 'top rows blended 50/50; pad rows dimmed sculpt', 'cyan = sculpt silhouette over reference; magenta/cyan contour; dashed = reference crop edge']
    for r in range(3):
        key = ['sbs', 'ov', 'sil'][r]; ims = [trio[v][key] for v in views]; cw = max(p.size[0] for p in ims)
        if r == 0:
            panels = [ims]
        else:
            if r == 1: panels.append(ims)
            else: panels.append(ims)
    compare = compose(panels, {'title': title, 'sub': sub, 'rows': rows, 'foot': foot}, cw)
    compare.save(out / ('%s_compare_4view_framed.png' % a.stage))
    silrow = compose([panels[2]], {'title': title, 'sub': sub, 'rows': [rows[2]], 'foot': [foot[2]]}, cw)
    silrow.save(out / ('%s_silhouette_4view_framed.png' % a.stage))
    (out / 'framing_metrics.json').write_text(json.dumps(metrics, indent=1), encoding='utf-8')
    bad = [v for v, m in metrics['views'].items() if m['touches_canvas_edge']]
    print('DONE make_compare_v7_1 stage=%s framed_canvas_ok=%s out=%s' % (a.stage, not bad, out))
if __name__ == '__main__':
    main()
