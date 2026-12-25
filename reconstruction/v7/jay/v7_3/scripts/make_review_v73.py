"""make_review_v73.py - v7.3 presentation sheets: clay 4-view, reference-beside-render, orbital close-ups,
profile overlay (labeled), topology/wireframe composites, checkpoint evolution strip.  PIL/numpy only."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
V73 = Path(__file__).resolve().parent.parent; ROOT = V73.parents[3]
REFS = ROOT / 'references/views/jay'; OUT = V73 / 'review'; OUT.mkdir(exist_ok=True)
FIN = V73 / 'renders/final'; HIR = V73 / 'renders/final_hi'; TOPO = V73 / 'renders/topology'; TAG = 'jay_v73_final'; TAGH = 'jay_v73_finalhi'
VIEWS = ['front', 'threequarter', 'side', 'back']; TITLES = {'front': 'FRONT', 'threequarter': 'THREE-QUARTER', 'side': 'SIDE', 'back': 'BACK'}
BG = (10, 11, 13); BAR = (18, 20, 24); HDR = (24, 27, 33); TXT = (236, 238, 242); DIM = (152, 158, 168); CYAN = (0, 229, 255)
def font(size, bold=False):
    for p in (['C:/Windows/Fonts/segoeuib.ttf'] if bold else ['C:/Windows/Fonts/segoeui.ttf']):
        try: return ImageFont.truetype(p, size)
        except Exception: pass
    return ImageFont.load_default()
def sheet(rows, labels, fname, title, sub, col_gap=12, pad=18, top=64, cap=34, row_h=None, foot=None):
    R = len(rows); C = len(rows[0]); cw = max(p.size[0] for r in rows for p in r)
    rh = row_h or [max(p.size[1] for p in r) for r in rows]
    W = pad * 2 + C * cw + (C - 1) * col_gap; H = top + sum(rh) + R * cap + pad + (30 if foot else 0)
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im); d.rectangle([0, 0, W, top - 14], fill=HDR); d.rectangle([0, 0, 6, top - 14], fill=CYAN)
    d.text((20, 12), title, font=font(24, True), fill=TXT); tw = d.textbbox((0, 0), sub, font=font(14))[2]; d.text((W - tw - 20, 18), sub, font=font(14), fill=DIM)
    y = top
    for r in range(R):
        for c in range(C):
            p = rows[r][c]; x = pad + c * (cw + col_gap) + (cw - p.size[0]) // 2; im.paste(p, (x, y))
        y += rh[r]; d.rectangle([pad, y + 4, W - pad, y + cap - 6], fill=BAR)
        for c in range(C): d.text((pad + c * (cw + col_gap) + 8, y + 8), labels[r][c], font=font(15, True), fill=TXT)
        y += cap
    if foot: d.text((pad, H - 26), foot, font=font(13), fill=DIM)
    im.save(OUT / fname); print('WROTE', fname, im.size)
clay = {v: Image.open(FIN / ('%s_%s.png' % (TAG, v))).convert('RGB') for v in VIEWS}
refs = {v: Image.open(REFS / ('ref_head_%s.png' % v)).convert('RGB') for v in VIEWS}
sheet([[clay[v] for v in VIEWS]], [['NEUTRAL CLAY | ' + TITLES[v] for v in VIEWS]], 'final_clay_4view.png', 'v7.3 final - neutral clay (actual mesh, calibrated cameras)',
      'reconstruction/v7/jay/v7_3/jay_head_blockout_v7_3.blend | Workbench clay | eyeballs = separate volumes with slightly darker neutral clay', foot='No hair / no lashes / no iris decoration / no materials beyond neutral clay shades.')
sheet([[refs[v] for v in VIEWS], [clay[v] for v in VIEWS]], [['REFERENCE | ' + TITLES[v] for v in VIEWS], ['v7.3 CLAY | ' + TITLES[v] for v in VIEWS]], 'final_ref_vs_clay_4view.png',
      'v7.3 final - reference beside calibrated render', 'identical calibrated crop grid, no per-view alignment')
# orbital close-ups (3x native)
hi = {v: Image.open(HIR / ('%s_%s.png' % (TAGH, v))).convert('RGB') for v in VIEWS}
BOX = {'front': (205, 300, 600, 500), 'threequarter': (290, 280, 655, 465), 'side': (440, 300, 680, 490)}
tiles = []
for v in ('front', 'threequarter', 'side'):
    u0, v0, u1, v1 = BOX[v]; c = hi[v].crop((u0 * 3, v0 * 3, u1 * 3, v1 * 3)); hh = 42
    t = Image.new('RGB', (c.size[0], c.size[1] + hh), BAR); d = ImageDraw.Draw(t); d.text((10, 5), 'ORBITAL REGION - %s (3x calibrated clay render)' % TITLES[v], font=font(19, True), fill=TXT)
    d.text((10, 26), 'eyeball volumes + welded eyelids + brow shelf | unretouched crop', font=font(12), fill=DIM); t.paste(c, (0, hh)); tiles.append(t)
    c.save(OUT / ('final_orbit_%s.png' % v))
cw = max(t.size[0] for t in tiles); rh = max(t.size[1] for t in tiles) + 8; gap = 14
im = Image.new('RGB', (cw * 3 + gap * 4, rh + 84), BG); d = ImageDraw.Draw(im); d.rectangle([0, 0, im.width, 56], fill=HDR); d.rectangle([0, 0, 6, 56], fill=CYAN)
d.text((20, 12), 'v7.3 final - orbital construction close-ups', font=font(24, True), fill=TXT); d.text((20, 40), 'actual mesh | front / three-quarter / side | calibrated 3x renders, no filters', font=font(13), fill=DIM)
for i, t in enumerate(tiles): im.paste(t, (gap + i * (cw + gap), 64))
im.save(OUT / 'final_orbit_closeups.png'); print('WROTE final_orbit_closeups.png', im.size)
# profile overlay (3x, labeled)
u0, v0, u1, v1 = 430, 180, 715, 725; ref_side = refs['side']; ref_crop = ref_side.resize((ref_side.size[0] * 3, ref_side.size[1] * 3), Image.LANCZOS).crop((u0 * 3, v0 * 3, u1 * 3, v1 * 3))
clay_side = hi['side'].crop((u0 * 3, v0 * 3, u1 * 3, v1 * 3)); alpha = Image.open(HIR / ('%s_side_alpha.png' % TAGH)).convert('RGBA').split()[3].crop((u0 * 3, v0 * 3, u1 * 3, v1 * 3))
A = np.asarray(alpha).astype(np.float32) / 255.0; mask = A >= 0.5; out = np.asarray(ref_crop).astype(np.float32); out[mask] = out[mask] * 0.58 + np.array(CYAN, np.float32) * 0.42
ov = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(ov); f = font(30, True)
for text, (pu, pv), (lx, ly) in [('FOREHEAD', (556, 300), (30, 330)), ('BROW', (591, 342), (30, 560)), ('NOSE', (614, 490), (30, 900)), ('LIPS', (579, 556), (30, 1150)), ('CHIN', (549, 640), (30, 1390))]:
    px, py = (pu - u0) * 3, (pv - v0) * 3; tw = d.textbbox((0, 0), text, font=f)[2]; th = d.textbbox((0, 0), text, font=f)[3]
    d.rectangle([lx - 6, ly - th - 8, lx + tw + 14, ly + 10], fill=(18, 20, 24), outline=(255, 230, 90), width=2); d.text((lx + 4, ly - th - 4), text, font=f, fill=(255, 230, 90))
    d.line([(lx + tw + 14, ly), (px, py)], fill=(255, 230, 90), width=3); d.ellipse([px - 8, py - 8, px + 8, py + 8], outline=(255, 230, 90), width=3)
gap = 16; W3 = ov.size[0] * 3 + gap * 2 + 40; H3 = 96 + ov.size[1] + 46
sh = Image.new('RGB', (W3, H3), BG); d = ImageDraw.Draw(sh); d.rectangle([0, 0, W3, 84], fill=HDR); d.rectangle([0, 0, 6, 84], fill=CYAN)
d.text((20, 12), 'v7.3 final - SIDE PROFILE overlay (calibrated 3x)', font=font(28, True), fill=TXT); d.text((20, 50), 'original reference | v7.3 clay | overlay: cyan = v7.3 silhouette over reference - same calibrated grid; labels = profile landmarks', font=font(15), fill=DIM)
for i, (im2, lab) in enumerate([(ref_crop, 'ORIGINAL REFERENCE (crop)'), (clay_side, 'v7.3 CLAY PROFILE'), (ov, 'OVERLAY: v7.3 silhouette over reference')]):
    x = 20 + i * (ov.size[0] + gap); sh.paste(im2, (x, 96)); d.rectangle([x, 96 + ov.size[1] + 4, x + ov.size[0], 96 + ov.size[1] + 34], fill=BAR); d.text((x + 8, 96 + ov.size[1] + 8), lab, font=font(16, True), fill=(CYAN if i == 1 else TXT))
sh.save(OUT / 'final_profile_overlay.png'); print('WROTE final_profile_overlay.png', sh.size)
# topology composites (clay + wire overlay)
wt = []
for v in ('front', 'threequarter', 'side'):
    wire = Image.open(TOPO / ('jay_v73_wire_orbit_%s.png' % v)).convert('RGBA'); u0, v0, u1, v1 = BOX[v]
    # wire image is native 3x grid (no pad): same coords as hi native 3x
    wc = wire.crop((u0 * 3, v0 * 3, u1 * 3, v1 * 3)); cc = hi[v].crop((u0 * 3, v0 * 3, u1 * 3, v1 * 3)).convert('RGBA')
    bg = Image.new('RGBA', cc.size, (96, 98, 102, 255)); comp = Image.alpha_composite(bg, cc); wa = wc.split()[3].point(lambda x: int(min(255, x * 1.15))); wk = Image.new('RGBA', wc.size, (10, 14, 22, 0)); wk.putalpha(wa); comp = Image.alpha_composite(comp, wk)
    c = comp.convert('RGB'); hh = 42; t = Image.new('RGB', (c.size[0], c.size[1] + hh), BAR); d = ImageDraw.Draw(t); d.text((10, 5), 'TOPOLOGY - %s orbital region (quad wireframe over clay)' % TITLES[v], font=font(19, True), fill=TXT); d.text((10, 26), 'body incl. welded eyelids: radial quad grid + collar; eyeball: UV sphere', font=font(12), fill=DIM); t.paste(c, (0, hh)); wt.append(t)
    c.save(OUT / ('final_topology_orbit_%s.png' % v))
cw = max(t.size[0] for t in wt); rh = max(t.size[1] for t in wt) + 8
im = Image.new('RGB', (cw * 3 + gap * 4 + 260, rh + 84), BG); d = ImageDraw.Draw(im); d.rectangle([0, 0, im.width, 56], fill=HDR); d.rectangle([0, 0, 6, 56], fill=CYAN)
d.text((20, 12), 'v7.3 final - orbital wireframe / topology inspection', font=font(24, True), fill=TXT); d.text((20, 40), 'calibrated 3x renders | wire overlay = dark lines composited over the neutral clay close-up', font=font(13), fill=DIM)
for i, t in enumerate(wt): im.paste(t, (gap + i * (cw + gap), 64))
wf = Image.open(TOPO / 'jay_v73_wire_full_front.png').convert('RGBA'); bg = Image.new('RGBA', wf.size, (96, 98, 102, 255)); wf2 = Image.alpha_composite(bg, wf).convert('RGB').resize((256, 242)); im.paste(wf2, (im.width - 268, 100))
im.save(OUT / 'final_topology_orbit.png'); print('WROTE final_topology_orbit.png', im.size)
# checkpoint evolution strip (TQ)
stages = [('renders/s1_orbital/jay_v73_s1_threequarter.png', 's1 orbital construction'), ('renders/s2_brow_orbit/jay_v73_s2_threequarter.png', 's2 brow shelf + orbit'), ('renders/s3_cranium/jay_v73_s3_threequarter.png', 's3 cranium + forehead'), ('renders/s4_nose_cheeks/jay_v73_s4_threequarter.png', 's4 nose + cheeks'), ('renders/s5_jaw_lips/jay_v73_s5_threequarter.png', 's5 jaw + chin + lips')]
tiles = []
for rel, lab in stages:
    p = V73 / rel
    if not p.exists(): print('missing', p); continue
    t = Image.open(p).convert('RGB'); tiles.append((t.resize((t.width // 2, t.height // 2), Image.LANCZOS), lab))
tiles.append((clay['threequarter'].resize((clay['threequarter'].width // 2, clay['threequarter'].height // 2), Image.LANCZOS), 's6 final'))
cw = max(t.size[0] for t, _ in tiles); rh = max(t.size[1] for t, _ in tiles); gap2 = 8
im = Image.new('RGB', (cw * len(tiles) + gap2 * (len(tiles) + 1), rh + 96), BG); d = ImageDraw.Draw(im); d.rectangle([0, 0, im.width, 56], fill=HDR); d.rectangle([0, 0, 6, 56], fill=CYAN)
d.text((20, 12), 'v7.3 checkpoint evolution - three-quarter view (calibrated, neutral clay)', font=font(22, True), fill=TXT)
for i, (t, lab) in enumerate(tiles):
    x = gap2 + i * (cw + gap2); im.paste(t, (x, 62)); d.rectangle([x, 62 + rh + 3, x + cw, 62 + rh + 29], fill=BAR); d.text((x + 6, 62 + rh + 7), lab, font=font(13, True), fill=TXT)
im.save(OUT / 'evolution_threequarter_strip.png'); print('WROTE evolution_threequarter_strip.png', im.size)
