"""make_review_03_2.py - visual acceptance review package builder (PIL/numpy only).
Sources: ACTUAL v7.1 final mesh renders:
  * calibrated native renders <v7_1>/renders/final/jay_v71_final_<view>.png  (1x, neutral clay)
  * 3x calibrated renders in _src/ (same camera, same ortho scale, 3x resolution; neutral clay)
  * original references (references/views/jay)
No retouching, filters, relighting, overlays-on-clay (only silhouette tint on the reference for the profile overlay).
"""
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REV = Path(__file__).resolve().parent
JAY = REV.parent                      # reconstruction/v7/jay
V71 = JAY / 'v7_1'
ROOT = JAY.parents[2]                 # public-repo
REFS = ROOT / 'references' / 'views' / 'jay'
FINAL = V71 / 'renders' / 'final'; TAGF = 'jay_v71_final'
SRC = REV / '_src'; TAGS = 'jay_v71_review'; S = 3
VIEWS = ['front', 'threequarter', 'side', 'back']
TITLES = {'front': 'FRONT', 'threequarter': 'THREE-QUARTER', 'side': 'SIDE', 'back': 'BACK'}
BG = (10, 11, 13); BAR = (18, 20, 24); HDR = (24, 27, 33); TXT = (236, 238, 242); DIM = (152, 158, 168)
CYAN = (0, 229, 255); CYAN_EDGE = (70, 245, 255); MAGENTA = (255, 0, 190)

def font(size, bold=False):
    for p in (['C:/Windows/Fonts/segoeuib.ttf', 'C:/Windows/Fonts/arialbd.ttf'] if bold else ['C:/Windows/Fonts/segoeui.ttf', 'C:/Windows/Fonts/arial.ttf']):
        try: return ImageFont.truetype(p, size)
        except Exception: pass
    return ImageFont.load_default()

def dilate(m, n=1):
    out = m.copy()
    for _ in range(n):
        p = np.pad(out, 1, mode='constant', constant_values=False); out = p[1:-1,1:-1]|p[:-2,1:-1]|p[2:,1:-1]|p[1:-1,:-2]|p[1:-1,2:]|p[:-2,:-2]|p[:-2,2:]|p[2:,:-2]|p[2:,2:]
    return out

def erode(m, n=1): return ~dilate(~m, n)

# ------------------------------------------------------------------ 1. neutral clay views
for v in VIEWS:
    shutil.copyfile(FINAL / ('%s_%s.png' % (TAGF, v)), REV / ('01_clay_%s.png' % v))
def four_view_sheet(out_name, title, sub, panels, labels):
    # panels: list of list of PIL images [row][col]
    rows = len(panels); cols = len(panels[0])
    cw = max(p.size[0] for r in panels for p in r); rh = [max(p.size[1] for p in r) for r in panels]
    gap = 12; pad = 18; top = 58; cap = 34
    W = pad * 2 + cols * cw + (cols - 1) * gap; H = top + sum(rh) + rows * cap + pad
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im); d.rectangle([0, 0, W, top - 10], fill=HDR); d.rectangle([0, 0, 6, top - 10], fill=CYAN)
    d.text((20, 12), title, font=font(24, True), fill=TXT); tw, th = d.textbbox((0, 0), sub, font=font(14))[2:]; d.text((W - tw - 20, 18), sub, font=font(14), fill=DIM)
    y = top
    for r in range(rows):
        for c in range(cols):
            p = panels[r][c]; x = pad + c * (cw + gap) + (cw - p.size[0]) // 2; im.paste(p, (x, y))
        y += rh[r]; d.rectangle([pad, y + 4, W - pad, y + cap - 6], fill=BAR)
        for c in range(cols): d.text((pad + c * (cw + gap) + 8, y + 8), labels[r][c], font=font(15, True), fill=TXT)
        y += cap
    im.save(REV / out_name); print('WROTE', out_name, im.size)
clay = {v: Image.open(REV / ('01_clay_%s.png' % v)).convert('RGB') for v in VIEWS}
labels4 = {'front': 'FRONT', 'threequarter': 'THREE-QUARTER', 'side': 'SIDE', 'back': 'BACK'}
four_view_sheet('01_clay_4view.png', 'v7.1 final - neutral clay, calibrated cameras', 'actual mesh: v7_1/jay_head_blockout_v7_1.blend | Workbench single-colour clay | no filters, no retouching',
                [[clay[v] for v in VIEWS]], [['NEUTRAL CLAY | ' + labels4[v] for v in VIEWS]])

# ------------------------------------------------------------------ 2. reference beside render
refs = {v: Image.open(REFS / ('ref_head_%s.png' % v)).convert('RGB') for v in VIEWS}
for v in VIEWS:
    r = refs[v]; c = clay[v]; gap = 12; W, H = r.size
    im = Image.new('RGB', (W * 2 + gap, H + 54), BG); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W * 2 + gap, 38], fill=HDR); d.rectangle([0, 0, 6, 38], fill=CYAN)
    d.text((18, 8), 'ORIGINAL REFERENCE', font=font(18, True), fill=TXT); d.text((W + gap + 18, 8), 'v7.1 SCULPT - calibrated camera (neutral clay)', font=font(18, True), fill=CYAN)
    d.text((W - 52, 11), 'vs', font=font(14, True), fill=DIM)
    im.paste(r, (0, 54)); im.paste(c, (W + gap, 54)); im.save(REV / ('02_ref_vs_clay_%s.png' % v))
pairs = [[[refs[v], clay[v]] for v in VIEWS]]
# 4-view: reference row, render row
im_rows = [[refs[v] for v in VIEWS], [clay[v] for v in VIEWS]]
four_view_sheet('02_ref_vs_clay_4view.png', 'v7.1 final - reference beside calibrated neutral-clay render', 'reference (top) | v7.1 sculpt (bottom) - identical calibrated crop grid, no per-view alignment',
                im_rows, [['REFERENCE | ' + labels4[v] for v in VIEWS], ['v7.1 CLAY | ' + labels4[v] for v in VIEWS]])

# ------------------------------------------------------------------ 3. close-ups (from 3x calibrated renders)
hi = {v: Image.open(SRC / ('%s_%s.png' % (TAGS, v))).convert('RGB') for v in VIEWS}
CROPS = {
    'front': {'eyes': (225, 325, 580, 495), 'nose': (312, 385, 492, 570), 'mouth': (292, 525, 508, 645), 'cheeks': (190, 415, 640, 640), 'jaw': (235, 565, 590, 735)},
    'threequarter': {'eyes': (315, 305, 615, 445), 'nose': (420, 380, 585, 520), 'mouth': (385, 480, 575, 600), 'cheeks': (245, 380, 645, 620), 'jaw': (235, 500, 610, 690)}}
CROP_TITLES = {'eyes': 'EYES / BROWS / ORBITAL RIDGE', 'nose': 'NOSE', 'mouth': 'MOUTH / LIPS', 'cheeks': 'CHEEKS / ZYGOMATIC', 'jaw': 'JAW / CHIN'}
for v in ('front', 'threequarter'):
    Wn, Hn = hi[v].size
    assert abs(Wn - refs[v].size[0] * S) <= 1 and abs(Hn - refs[v].size[1] * S) <= 1, (v, (Wn, Hn))
    tiles = []
    for name in ('eyes', 'nose', 'mouth', 'cheeks', 'jaw'):
        u0, v0, u1, v1 = CROPS[v][name]
        crop = hi[v].crop((u0 * S, v0 * S, u1 * S, v1 * S))
        crop.save(REV / ('03_%s_%s.png' % ('front' if v == 'front' else 'threequarter', name)))
        # labeled tile: header + crop + note of native crop box
        hh = 44; tile = Image.new('RGB', (crop.size[0], crop.size[1] + hh), BAR); d = ImageDraw.Draw(tile)
        d.text((10, 5), '%s - %s' % (TITLES[v], CROP_TITLES[name]), font=font(20, True), fill=TXT)
        d.text((10, 26), 'calibrated 3x render, unretouched crop  [native px %d,%d - %d,%d]' % (u0, v0, u1, v1), font=font(12), fill=DIM)
        tile.paste(crop, (0, hh)); tiles.append(tile)
    # sheet: 2 columns; row1 eyes+cheeks, row2 nose+jaw, row3 mouth
    colw = max(t.size[0] for t in tiles) + 24
    order = [0, 3, 1, 4, 2]
    rowsdef = [[tiles[0], tiles[3]], [tiles[1], tiles[4]], [tiles[2], None]]
    rh = [max(t.size[1] for t in row if t is not None) + 16 for row in rowsdef]
    top = 58; gap = 14; Ws = colw * 2 + 3 * gap; Hs = top + sum(rh) + gap
    sheet = Image.new('RGB', (Ws, Hs), BG); d = ImageDraw.Draw(sheet); d.rectangle([0, 0, Ws, top - 10], fill=HDR); d.rectangle([0, 0, 6, top - 10], fill=CYAN)
    d.text((20, 12), 'v7.1 final - %s close-ups (neutral clay, actual mesh)' % TITLES[v], font=font(24, True), fill=TXT)
    d.text((20, 40), 'calibrated camera, 3x resolution, direct crops - no retouching / no added detail', font=font(13), fill=DIM)
    y = top
    for r, row in enumerate(rowsdef):
        for c, t in enumerate(row):
            if t is None: continue
            x = gap + c * (colw + gap) + (colw - t.size[0]) // 2; sheet.paste(t, (x, y))
        y += rh[r]
    fname = '03_closeups_%s.png' % ('front' if v == 'front' else 'threequarter'); sheet.save(REV / fname); print('WROTE', fname, sheet.size)

# ------------------------------------------------------------------ 4. side-profile overlay (3x, calibrated)
u0, v0, u1, v1 = 430, 180, 715, 725
ref_side = refs['side']; ref_crop = ref_side.resize((ref_side.size[0] * S, ref_side.size[1] * S), Image.LANCZOS).crop((u0 * S, v0 * S, u1 * S, v1 * S))
clay_side = hi['side'].crop((u0 * S, v0 * S, u1 * S, v1 * S))
alpha = Image.open(SRC / ('%s_side_alpha.png' % TAGS)).convert('RGBA').split()[3].crop((u0 * S, v0 * S, u1 * S, v1 * S))
A = np.asarray(alpha).astype(np.float32) / 255.0; mask = A >= 0.5
base = np.asarray(ref_crop).astype(np.float32); out = base.copy()
out[mask] = out[mask] * 0.58 + np.array(CYAN, np.float32) * 0.42
out[dilate(mask, 2) & ~mask] = MAGENTA; out[mask & ~erode(mask, 2)] = CYAN_EDGE
ov = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(ov)
# landmark labels (native side-ref px -> crop-local x3 coords)
# labels in overlay-panel (crop-local) coordinates: label box anchored at left, target = native side-ref px
LABELS = [('FOREHEAD', (556, 300), (30, 330)), ('BROW', (591, 342), (30, 560)), ('NOSE', (614, 490), (30, 900)), ('LIPS', (579, 556), (30, 1150)), ('CHIN', (549, 640), (30, 1390))]
f = font(30, True)
for text, (pu, pv), (lx, ly) in LABELS:
    px, py = (pu - u0) * S, (pv - v0) * S
    tw = d.textbbox((0, 0), text, font=f)[2]; th = d.textbbox((0, 0), text, font=f)[3]
    d.rectangle([lx - 6, ly - th - 8, lx + tw + 14, ly + 10], fill=(18, 20, 24), outline=(255, 230, 90), width=2)
    d.text((lx + 4, ly - th - 4), text, font=f, fill=(255, 230, 90))
    d.line([(lx + tw + 14, ly), (px, py)], fill=(255, 230, 90), width=3)
    d.ellipse([px - 8, py - 8, px + 8, py + 8], outline=(255, 230, 90), width=3)
# legend strip
ov.save(REV / '04_side_profile_overlay_only.png')
cw, chh = ov.size; gap = 16; top = 96; foot = 46
W3 = cw * 3 + gap * 2 + 40; H3 = top + chh + foot
sheet = Image.new('RGB', (W3, H3), BG); d = ImageDraw.Draw(sheet); d.rectangle([0, 0, W3, top - 12], fill=HDR); d.rectangle([0, 0, 6, top - 12], fill=CYAN)
d.text((20, 12), 'v7.1 final - SIDE PROFILE overlay (calibrated camera, 3x)', font=font(28, True), fill=TXT)
d.text((20, 50), 'original side reference | actual v7.1 clay profile | overlay: cyan = v7.1 silhouette over reference, magenta/cyan = contour - same calibrated grid, no alignment per image', font=font(15), fill=DIM)
for i, (im, lab) in enumerate([(ref_crop, 'ORIGINAL REFERENCE (3x upscaled crop)'), (clay_side, 'v7.1 CLAY PROFILE (calibrated 3x render)'), (ov, 'OVERLAY: v7.1 silhouette over reference')]):
    x = 20 + i * (cw + gap); sheet.paste(im, (x, top)); d.rectangle([x, top + chh + 4, x + cw, top + chh + 34], fill=BAR); d.text((x + 8, top + chh + 8), lab, font=font(16, True), fill=(TXT if i != 1 else CYAN))
sheet.save(REV / '04_side_profile_overlay.png'); print('WROTE 04_side_profile_overlay.png', sheet.size)

# ------------------------------------------------------------------ 5. hi-res neutral three-quarter
shutil.copyfile(SRC / ('%s_threequarter.png' % TAGS), REV / '05_threequarter_neutral_hi_res.png')
print('WROTE 05_threequarter_neutral_hi_res.png', Image.open(REV / '05_threequarter_neutral_hi_res.png').size)
