"""make_review_v74.py - v7.4 review sheets (clay 4-view, ref-vs-clay, eye close-ups, profile overlay,
orbit & hair wireframe/topology composites, hair 4-view, v7.3->v7.4 before/after, checkpoint strip)."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
V74 = Path(__file__).resolve().parent.parent; JAY = V74.parent; ROOT = V74.parents[3]
REFS = ROOT / 'references/views/jay'; OUT = V74 / 'review'; OUT.mkdir(exist_ok=True)
FIN = V74 / 'renders/final'; HIR = V74 / 'renders/final_hi'; H2 = V74 / 'renders/hair2x'; TOPO = V74 / 'renders/topology'
TAG = 'jay_v74_final'; TAGH = 'jay_v74_finalhi'; TAG2 = 'jay_v74_h2x'
VIEWS = ['front', 'threequarter', 'side', 'back']; T = {'front': 'FRONT', 'threequarter': 'THREE-QUARTER', 'side': 'SIDE', 'back': 'BACK'}
BG = (10, 11, 13); BAR = (18, 20, 24); HDR = (24, 27, 33); TXT = (236, 238, 242); DIM = (152, 158, 168); CYAN = (0, 229, 255)
def font(size, bold=False):
    for p in (['C:/Windows/Fonts/segoeuib.ttf'] if bold else ['C:/Windows/Fonts/segoeui.ttf']):
        try: return ImageFont.truetype(p, size)
        except Exception: pass
    return ImageFont.load_default()
def sheet(rows, labels, fname, title, sub, gap=12, pad=18, top=64, cap=34, row_h=None, foot=None):
    R = len(rows); C = len(rows[0]); cw = max(p.size[0] for r in rows for p in r); rh = row_h or [max(p.size[1] for p in r) for r in rows]
    W = pad * 2 + C * cw + (C - 1) * gap; H = top + sum(rh) + R * cap + pad + (30 if foot else 0)
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im); d.rectangle([0, 0, W, top - 14], fill=HDR); d.rectangle([0, 0, 6, top - 14], fill=CYAN)
    d.text((20, 12), title, font=font(24, True), fill=TXT); tw = d.textbbox((0, 0), sub, font=font(14))[2]; d.text((W - tw - 20, 18), sub, font=font(14), fill=DIM)
    y = top
    for r in range(R):
        for c in range(C):
            p = rows[r][c]; x = pad + c * (cw + gap) + (cw - p.size[0]) // 2; im.paste(p, (x, y))
        y += rh[r]; d.rectangle([pad, y + 4, W - pad, y + cap - 6], fill=BAR)
        for c in range(C): d.text((pad + c * (cw + gap) + 8, y + 8), labels[r][c], font=font(15, True), fill=TXT)
        y += cap
    if foot: d.text((pad, H - 26), foot, font=font(13), fill=DIM)
    im.save(OUT / fname); print('WROTE', fname, im.size)
def tile(c, cap1, cap2, hh=42):
    t = Image.new('RGB', (c.size[0], c.size[1] + hh), BAR); d = ImageDraw.Draw(t); d.text((10, 5), cap1, font=font(19, True), fill=TXT); d.text((10, 26), cap2, font=font(12), fill=DIM); t.paste(c, (0, hh)); return t
def grid_of_tiles(tiles, fname, title, sub, cols=None):
    cols = cols or len(tiles); rows = (len(tiles) + cols - 1) // cols
    cw = max(t.size[0] for t in tiles) + 10; rh = max(t.size[1] for t in tiles) + 10; gap = 10
    im = Image.new('RGB', (cols * cw + gap, 70 + rows * rh), BG); d = ImageDraw.Draw(im); d.rectangle([0, 0, im.width, 56], fill=HDR); d.rectangle([0, 0, 6, 56], fill=CYAN)
    d.text((20, 12), title, font=font(24, True), fill=TXT); d.text((20, 40), sub, font=font(13), fill=DIM)
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols); im.paste(t, (10 + c * cw, 70 + r * rh))
    im.save(OUT / fname); print('WROTE', fname, im.size)
clay = {v: Image.open(FIN / ('%s_%s.png' % (TAG, v))).convert('RGB') for v in VIEWS}
refs = {v: Image.open(REFS / ('ref_head_%s.png' % v)).convert('RGB') for v in VIEWS}
sheet([[clay[v] for v in VIEWS]], [['NEUTRAL CLAY | ' + T[v] for v in VIEWS]], 'final_clay_4view.png', 'v7.4 final - neutral clay (actual mesh, calibrated cameras)',
      'jay_head_blockout_v7_4.blend | skin/eyelid/brow: light clay; eyes: sclera+iris+pupil+cornea components; hair: darker neutral clay locks', foot='No hair fibers/strand wisps yet - hair is a layered lock blockout. No lashes/eyeliner/iris texture.')
sheet([[refs[v] for v in VIEWS], [clay[v] for v in VIEWS]], [['REFERENCE | ' + T[v] for v in VIEWS], ['v7.4 CLAY | ' + T[v] for v in VIEWS]], 'final_ref_vs_clay_4view.png', 'v7.4 final - reference beside calibrated render', 'identical calibrated crop grid, no per-view alignment')
# eye / orbital close-ups (3x)
hi = {v: Image.open(HIR / ('%s_%s.png' % (TAGH, v))).convert('RGB') for v in ('front', 'threequarter', 'side')}
BOX = {'front': (205, 300, 600, 500), 'threequarter': (290, 280, 655, 465), 'side': (440, 300, 680, 490)}
tiles = []
for v in ('front', 'threequarter', 'side'):
    u0, v0, u1, v1 = BOX[v]; c = hi[v].crop((u0 * 3, v0 * 3, u1 * 3, v1 * 3)); c.save(OUT / ('final_orbit_%s.png' % v))
    tiles.append(tile(c, 'EYES / ORBITAL REGION - %s (3x calibrated clay render)' % T[v], 'constructed sclera + iris + pupil + corneal dome | refined lids / brow | unretouched crop'))
grid_of_tiles(tiles, 'final_orbit_closeups.png', 'v7.4 final - eye & orbital close-ups', 'actual mesh | front / three-quarter / side | calibrated 3x renders, no filters')
# profile overlay (3x, labeled)
u0, v0, u1, v1 = 430, 180, 715, 725; ref_side = refs['side']
ref_crop = ref_side.resize((ref_side.size[0] * 3, ref_side.size[1] * 3), Image.LANCZOS).crop((u0 * 3, v0 * 3, u1 * 3, v1 * 3))
clay_side = hi['side'].crop((u0 * 3, v0 * 3, u1 * 3, v1 * 3)); alpha = Image.open(HIR / ('%s_side_alpha.png' % TAGH)).convert('RGBA').split()[3].crop((u0 * 3, v0 * 3, u1 * 3, v1 * 3))
A = np.asarray(alpha).astype(np.float32) / 255.0; mask = A >= 0.5; out = np.asarray(ref_crop).astype(np.float32); out[mask] = out[mask] * 0.58 + np.array(CYAN, np.float32) * 0.42
ov = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(ov); f = font(30, True)
for text, (pu, pv), (lx, ly) in [('FOREHEAD', (556, 300), (30, 330)), ('BROW', (591, 342), (30, 560)), ('NOSE', (614, 490), (30, 900)), ('LIPS', (579, 556), (30, 1150)), ('CHIN', (549, 640), (30, 1390))]:
    px, py = (pu - u0) * 3, (pv - v0) * 3; tw = d.textbbox((0, 0), text, font=f)[2]; th = d.textbbox((0, 0), text, font=f)[3]
    d.rectangle([lx - 6, ly - th - 8, lx + tw + 14, ly + 10], fill=(18, 20, 24), outline=(255, 230, 90), width=2); d.text((lx + 4, ly - th - 4), text, font=f, fill=(255, 230, 90))
    d.line([(lx + tw + 14, ly), (px, py)], fill=(255, 230, 90), width=3); d.ellipse([px - 8, py - 8, px + 8, py + 8], outline=(255, 230, 90), width=3)
gap = 16; W3 = ov.size[0] * 3 + gap * 2 + 40; H3 = 96 + ov.size[1] + 46
sh = Image.new('RGB', (W3, H3), BG); d = ImageDraw.Draw(sh); d.rectangle([0, 0, W3, 84], fill=HDR); d.rectangle([0, 0, 6, 84], fill=CYAN)
d.text((20, 12), 'v7.4 final - SIDE PROFILE overlay (calibrated 3x, face only)', font=font(28, True), fill=TXT); d.text((20, 50), 'original reference | v7.4 clay face (bald, eyes closed by lids in profile) | overlay: cyan = face silhouette over reference - preserved from v7.1/v7.3', font=font(15), fill=DIM)
for i, (im2, lab) in enumerate([(ref_crop, 'ORIGINAL REFERENCE (crop)'), (clay_side, 'v7.4 CLAY PROFILE'), (ov, 'OVERLAY: v7.4 face silhouette over reference')]):
    x = 20 + i * (ov.size[0] + gap); sh.paste(im2, (x, 96)); d.rectangle([x, 96 + ov.size[1] + 4, x + ov.size[0], 96 + ov.size[1] + 34], fill=BAR); d.text((x + 8, 96 + ov.size[1] + 8), lab, font=font(16, True), fill=(CYAN if i == 1 else TXT))
sh.save(OUT / 'final_profile_overlay.png'); print('WROTE final_profile_overlay.png', sh.size)
# orbit wireframe composites over clay (3x)
wt = []
for v in ('front', 'threequarter', 'side'):
    wire = Image.open(TOPO / ('jay_v74_wire_orbit_%s.png' % v)).convert('RGBA'); u0, v0, u1, v1 = BOX[v]
    wc = wire.crop((u0 * 3, v0 * 3, u1 * 3, v1 * 3)); cc = hi[v].crop((u0 * 3, v0 * 3, u1 * 3, v1 * 3)).convert('RGBA')
    bg = Image.new('RGBA', cc.size, (96, 98, 102, 255)); comp = Image.alpha_composite(bg, cc); wa = wc.split()[3].point(lambda x: int(min(255, x * 1.15))); wk = Image.new('RGBA', wc.size, (10, 14, 22, 0)); wk.putalpha(wa); comp = Image.alpha_composite(comp, wk)
    c = comp.convert('RGB'); c.save(OUT / ('final_topology_orbit_%s.png' % v)); wt.append(tile(c, 'ORBITAL TOPOLOGY - %s (wire over clay)' % T[v], 'body quad grid: eyelid shell + collar; eye: sclera / iris / pupil meshes'))
grid_of_tiles(wt, 'final_topology_orbit.png', 'v7.4 final - orbital wireframe / topology inspection', 'calibrated 3x | dark wire lines composited over the neutral clay close-up')
# hair 4-view clay (1x) + hair wire composites (2x)
sheet([[clay[v] for v in VIEWS]], [['v7.4 HAIR BLOCKOUT - NEUTRAL CLAY | ' + T[v] for v in VIEWS]], 'final_hair_4view.png', 'v7.4 final - hair blockout, four calibrated views',
      '55 editable mesh parts (scalp cap + 54 swept locks): centre part, crown volume, swept sides, curtain bangs, temple/sideburn layers, rear mass', foot='Darker neutral clay (0.205, 0.178, 0.160); lighting/cameras identical to the reference-calibrated clay renders.')
clay2 = {v: Image.open(H2 / ('%s_%s_framed.png' % (TAG2, v))).convert('RGB') for v in VIEWS}
ht = []
HB = {'front': (80, 20, 745, 520), 'threequarter': (0, 20, 690, 500), 'side': (0, 20, 700, 520), 'back': (75, 25, 705, 500)}
for v in VIEWS:
    wire = Image.open(TOPO / ('jay_v74_wire_hair_%s.png' % v)).convert('RGBA'); u0, v0, u1, v1 = HB[v]
    wc = wire.crop((u0 * 2, v0 * 2, u1 * 2, v1 * 2)); cc = clay2[v].crop((u0 * 2, v0 * 2, u1 * 2, v1 * 2)).convert('RGBA')
    bg = Image.new('RGBA', cc.size, (98, 100, 104, 255)); comp = Image.alpha_composite(bg, cc); wa = wc.split()[3].point(lambda x: int(min(255, x * 1.1))); wk = Image.new('RGBA', wc.size, (8, 10, 16, 0)); wk.putalpha(wa); comp = Image.alpha_composite(comp, wk)
    c = comp.convert('RGB'); c.save(OUT / ('final_topology_hair_%s.png' % v)); ht.append(tile(c, 'HAIR TOPOLOGY - %s (wire over clay, 2x)' % T[v], 'scalp cap + swept lock ribbons (sections, tapered tips) - real mesh'))
grid_of_tiles(ht, 'final_topology_hair.png', 'v7.4 final - hair blockout wireframe / topology inspection', 'every lock is an editable swept mesh object (rooted on the cap, tapered tip) - no particle hair / no textures', cols=2)
# before/after v7.3 -> v7.4
v73 = JAY / 'v7_3/renders/final'
try:
    old = {v: Image.open(v73 / ('jay_v73_final_%s.png' % v)).convert('RGB') for v in VIEWS}
    sheet([[old[v] for v in VIEWS], [clay[v] for v in VIEWS]], [['v7.3 BEFORE | ' + T[v] for v in VIEWS], ['v7.4 AFTER | ' + T[v] for v in VIEWS]], 'before_after_v73_v74_4view.png', 'v7.3 (before) -> v7.4 (after) - calibrated neutral clay', 'eyes/eyelids, centred/refined brow, ears, hair blockout, asymmetry')
except Exception as e: print('skip before/after', e)
# checkpoint strip (TQ)
st = [('renders/p0_eyes_ears/jay_v74_p0_threequarter.png', 'p0 eyes + ears'), ('renders/s1_eyelids/jay_v74_s1_threequarter.png', 's1 eyelids/brow'), ('renders/s2_proportions/jay_v74_s2_threequarter.png', 's2 proportions+asym'), ('renders/final/jay_v74_final_threequarter.png', 'final')]
tiles = []
for rel, lab in st:
    p = V74 / rel
    if not p.exists(): print('missing', p); continue
    t = Image.open(p).convert('RGB'); tiles.append((t.resize((t.width * 2 // 3, t.height * 2 // 3), Image.LANCZOS), lab))
if tiles:
    cw = max(t.size[0] for t, _ in tiles); rh = max(t.size[1] for t, _ in tiles); gap2 = 8
    im = Image.new('RGB', (cw * len(tiles) + gap2 * (len(tiles) + 1), rh + 96), BG); d = ImageDraw.Draw(im); d.rectangle([0, 0, im.width, 56], fill=HDR); d.rectangle([0, 0, 6, 56], fill=CYAN)
    d.text((20, 12), 'v7.4 checkpoint evolution - three-quarter view (calibrated neutral clay)', font=font(22, True), fill=TXT)
    for i, (t, lab) in enumerate(tiles):
        x = gap2 + i * (cw + gap2); im.paste(t, (x, 62)); d.rectangle([x, 62 + rh + 3, x + cw, 62 + rh + 29], fill=BAR); d.text((x + 6, 62 + rh + 7), lab, font=font(13, True), fill=TXT)
    im.save(OUT / 'evolution_threequarter_strip.png'); print('WROTE evolution_threequarter_strip.png')
