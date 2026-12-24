"""make_compare.py - reference vs calibrated-sculpt comparison sheets for V7 Jay.

Runs under the PIL + numpy venv Python (NOT Blender's bundled Python):

    python make_compare.py --stage s0_base --render-dir DIR --tag jay_v7_s0_base
        [--out COMPARISONS_ROOT] [--views front,threequarter,side,back] [--refs-dir DIR]

Inputs
    <render-dir>/<tag>_<view>.png         opaque clay render    (render_v7.py)
    <render-dir>/<tag>_<view>_alpha.png   RGBA silhouette pass  (render_v7.py)
    <refs-dir>/ref_head_<view>.png        original reference crop
                                          (default: references/views/jay)

Outputs (in <comparisons-root>/<stage>/; root defaults to reconstruction/v7/jay/comparisons)
    <view>_side_by_side.png        REFERENCE | SCULPT (calibrated camera), native crop size
    <view>_overlay50.png           50 % blend of reference and clay render
    <view>_silhouette_overlay.png  reference + cyan sculpt silhouette (40 % fill) and a crisp
                                   cyan/magenta contour line, footer legend
    <stage>_compare_4view.png      columns = views, rows = side-by-side / 50 % overlay /
                                   silhouette overlay (equal column widths, aspect kept)
    <stage>_silhouette_4view.png   one row of the silhouette overlays
    metrics.json                   silhouette mask area / bbox / frame contact per view

Nothing is aligned per view: render and reference share the native crop pixel grid.
If the render was made with --res-scale != 1 it is resampled (LANCZOS) to the native
reference size before compositing.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]                                      # public-repo
DEFAULT_REFS = ROOT / 'references' / 'views' / 'jay'
DEFAULT_COMPARISONS = HERE.parent / 'comparisons'
VIEW_ORDER = ['front', 'threequarter', 'side', 'back']

# ---- palette ---------------------------------------------------------------
BG = (10, 11, 13)
BAR = (18, 20, 24)
FOOT_BG = (15, 16, 19)
LINE = (46, 50, 58)
TXT = (236, 238, 242)
DIM = (152, 158, 168)
FOOT_TXT = (206, 211, 221)
ACCENT = (0, 229, 255)                                      # cyan (sculpt side)
REF_ACCENT = (138, 144, 154)                                # neutral grey (reference side)
CYAN = (0, 229, 255)
CYAN_EDGE = (70, 245, 255)
MAGENTA = (255, 0, 190)
FILL_ALPHA = 0.40

BAR_H = 46
FOOT_H = 38
PAIR_GAP = 8
HDR_H = 74
PAD = 16
GAP = 12
GUTTER = 58

_FONT_PATHS = {
    True: ['C:/Windows/Fonts/segoeuib.ttf', 'C:/Windows/Fonts/arialbd.ttf',
           '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
           '/System/Library/Fonts/Supplemental/Arial Bold.ttf'],
    False: ['C:/Windows/Fonts/segoeui.ttf', 'C:/Windows/Fonts/arial.ttf',
            '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
            '/System/Library/Fonts/Supplemental/Arial.ttf'],
}
_FONT_CACHE = {}


def load_font(size, bold=False):
    """Bold/regular TrueType font when available, else PIL's built-in scalable default."""
    key = (size, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    font = None
    for candidate in _FONT_PATHS[bold]:
        try:
            font = ImageFont.truetype(candidate, size)
            break
        except Exception:                                        # noqa: BLE001 - try next font
            continue
    if font is None:
        try:
            font = ImageFont.load_default(size=size)
        except TypeError:                                        # Pillow < 10.1 fixed-size bitmap font
            font = ImageFont.load_default()
    _FONT_CACHE[key] = font
    return font


# ---- image loading ---------------------------------------------------------
def load_rgb(path, size=None):
    """Open an image as RGB; optionally resample (LANCZOS) to size = (w, h)."""
    if not path.is_file():
        raise FileNotFoundError('missing image: %s' % path)
    with Image.open(path) as im:
        out = im.convert('RGB')
    if size is not None and out.size != tuple(size):
        out = out.resize(tuple(size), Image.Resampling.LANCZOS)
    return out


def load_alpha(path, size=None):
    """Alpha channel of the silhouette pass as float32 in [0, 1], resampled if needed."""
    if not path.is_file():
        raise FileNotFoundError('missing silhouette alpha pass: %s' % path)
    with Image.open(path) as im:
        if 'A' not in im.getbands():
            raise ValueError('%s has no alpha channel (expected RGBA from render_v7.py)' % path)
        alpha = im.getchannel('A')
    if size is not None and alpha.size != tuple(size):
        alpha = alpha.resize(tuple(size), Image.Resampling.LANCZOS)
    return np.asarray(alpha, dtype=np.float32) / 255.0


# ---- silhouette overlay ----------------------------------------------------
def contour_rings(mask):
    """1-px inner boundary ring (on the mask) and 1-px outer ring (just outside), 4-neighbourhood."""
    m = mask.astype(bool)
    er = m.copy()
    er[1:, :] &= m[:-1, :]
    er[:-1, :] &= m[1:, :]
    er[:, 1:] &= m[:, :-1]
    er[:, :-1] &= m[:, 1:]
    inner = m & ~er
    dil = m.copy()
    dil[1:, :] |= m[:-1, :]
    dil[:-1, :] |= m[1:, :]
    dil[:, 1:] |= m[:, :-1]
    dil[:, :-1] |= m[:, 1:]
    outer = dil & ~m
    return inner, outer


def make_silhouette_overlay(ref, alpha):
    """Original reference + translucent cyan silhouette fill + crisp cyan/magenta contour."""
    base = np.asarray(ref, dtype=np.float32)
    weight = (FILL_ALPHA * alpha)[..., None]
    out = base * (1.0 - weight) + np.asarray(CYAN, dtype=np.float32) * weight
    mask = alpha >= 0.5
    if mask.any():
        inner, outer = contour_rings(mask)
        out[inner] = np.asarray(CYAN_EDGE, dtype=np.float32)     # crisp cyan edge on the mask
        out[outer] = np.asarray(MAGENTA, dtype=np.float32)       # magenta rim just outside
    return Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8), 'RGB')


def make_overlay50(ref, render):
    """Exact 50 / 50 blend of reference and clay render (rounded)."""
    a = np.asarray(ref, dtype=np.float32)
    b = np.asarray(render, dtype=np.float32)
    return Image.fromarray(np.clip(np.rint(0.5 * a + 0.5 * b), 0, 255).astype(np.uint8), 'RGB')


# ---- drawing helpers -------------------------------------------------------
def draw_bar(draw, x0, x1, title, right=None, accent=ACCENT, height=BAR_H, title_size=21):
    """Dark label strip spanning [x0, x1) at the top of an image."""
    draw.rectangle([x0, 0, x1 - 1, height - 1], fill=BAR)
    draw.rectangle([x0, height - 1, x1 - 1, height - 1], fill=LINE)
    draw.rectangle([x0, 0, x0 + 3, height - 2], fill=accent)
    cy = (height - 1) // 2
    draw.text((x0 + 16, cy), title, font=load_font(title_size, True), fill=TXT, anchor='lm')
    if right:
        draw.text((x1 - 14, cy), right, font=load_font(15), fill=DIM, anchor='rm')


def compose_side_by_side(view, ref, render, tag):
    """REFERENCE | SCULPT (calibrated camera) at native reference resolution."""
    w, h = ref.size
    im = Image.new('RGB', (w * 2 + PAIR_GAP, BAR_H + h), BG)
    im.paste(ref, (0, BAR_H))
    im.paste(render, (w + PAIR_GAP, BAR_H))
    draw = ImageDraw.Draw(im)
    draw_bar(draw, 0, w, 'REFERENCE  |  %s' % view.upper(), accent=REF_ACCENT)
    draw_bar(draw, w + PAIR_GAP, w * 2 + PAIR_GAP, 'SCULPT (calibrated camera)  |  %s' % view.upper(),
             right=tag, accent=ACCENT)
    return im


def compose_single(view, base, tag, title, accent=ACCENT, footer=''):
    """Title bar + full-resolution panel + optional footer note strip."""
    w, h = base.size
    foot = FOOT_H if footer else 0
    im = Image.new('RGB', (w, BAR_H + h + foot), BG)
    im.paste(base, (0, BAR_H))
    draw = ImageDraw.Draw(im)
    draw_bar(draw, 0, w, '%s  |  %s' % (title, view.upper()), right=tag, accent=accent)
    if footer:
        y0 = BAR_H + h
        draw.rectangle([0, y0, w - 1, y0 + FOOT_H - 1], fill=FOOT_BG)
        draw.rectangle([0, y0, w - 1, y0], fill=LINE)
        draw.text((16, y0 + (FOOT_H - 1) // 2), footer, font=load_font(17), fill=FOOT_TXT, anchor='lm')
    return im


def rotated_label(text):
    """Vertical (bottom-to-top) row label rendered onto a BG-coloured RGB tile."""
    font = load_font(20, True)
    probe = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    tw = int(probe.textlength(text, font=font))
    tile = Image.new('RGB', (tw + 20, 34), BG)
    ImageDraw.Draw(tile).text(((tw + 20) // 2, 17), text, font=font, fill=DIM, anchor='mm')
    return tile.rotate(90, expand=True)


def make_grid(out_path, cells, row_labels, header_left, header_right, accent=ACCENT):
    """Compose a labelled grid: equal column widths (padded, aspect kept), centred cells."""
    nrows = len(cells)
    ncols = len(cells[0])
    gutter = GUTTER if any(lbl for lbl in row_labels) else 0
    col_w = max(cell.width for row in cells for cell in row)
    row_h = [max(cell.height for cell in row) for row in cells]
    W = 2 * PAD + gutter + ncols * col_w + (ncols - 1) * GAP
    H = HDR_H + PAD + sum(row_h) + GAP * (nrows - 1) + PAD
    sheet = Image.new('RGB', (W, H), BG)
    draw = ImageDraw.Draw(sheet)

    # full-width dark header strip
    draw.rectangle([0, 0, W - 1, HDR_H - 1], fill=BAR)
    draw.rectangle([0, HDR_H - 1, W - 1, HDR_H - 1], fill=LINE)
    draw.rectangle([0, 0, 5, HDR_H - 2], fill=accent)
    draw.text((PAD + 6, (HDR_H - 1) // 2), header_left, font=load_font(27, True), fill=TXT, anchor='lm')
    draw.text((W - PAD, (HDR_H - 1) // 2), header_right, font=load_font(17), fill=DIM, anchor='rm')

    y = HDR_H + PAD
    for r, row in enumerate(cells):
        label = row_labels[r]
        if label:
            rot = rotated_label(label)
            sheet.paste(rot, (PAD + (GUTTER - rot.width) // 2, y + (row_h[r] - rot.height) // 2))
        for c, cell in enumerate(row):
            x0 = PAD + gutter + c * (col_w + GAP)
            sheet.paste(cell, (x0 + (col_w - cell.width) // 2, y + (row_h[r] - cell.height) // 2))
        y += row_h[r] + GAP

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, optimize=True)
    return sheet.size


# ---- metrics ---------------------------------------------------------------
def mask_metrics(alpha, ref_size, render_size):
    """Silhouette mask area / bbox (no IoU: there is no reference silhouette mask)."""
    h, w = alpha.shape
    mask = alpha >= 0.5
    area = int(mask.sum())
    out = {
        'reference_px': [int(ref_size[0]), int(ref_size[1])],
        'render_px': [int(render_size[0]), int(render_size[1])],
        'mask_area_px': area,
        'alpha_sum_px': round(float(alpha.sum()), 2),
        'mask_area_fraction': round(area / float(w * h), 6),
        'mask_bbox_px': None,
        'mask_bbox_wh_px': None,
        'mask_bbox_center_px': None,
        'mask_touches_frame': False,
        'mask_touches_frame_edges': [],
    }
    if area:
        ys, xs = np.nonzero(mask)
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        edges = []
        if mask[:, 0].any():
            edges.append('left')
        if mask[0, :].any():
            edges.append('top')
        if mask[:, -1].any():
            edges.append('right')
        if mask[-1, :].any():
            edges.append('bottom')
        out.update({
            'mask_bbox_px': [x0, y0, x1, y1],          # [left, top, right, bottom], right/bottom exclusive
            'mask_bbox_wh_px': [x1 - x0, y1 - y0],
            'mask_bbox_center_px': [round((x0 + x1 - 1) / 2.0, 1), round((y0 + y1 - 1) / 2.0, 1)],
            'mask_touches_frame': bool(edges),
            'mask_touches_frame_edges': edges,
        })
    return out


# ---- per-view build --------------------------------------------------------
def build_view(view, tag, refs_dir, render_dir, stage_dir):
    ref_path = refs_dir / ('ref_head_%s.png' % view)
    clay_path = render_dir / ('%s_%s.png' % (tag, view))
    alpha_path = render_dir / ('%s_%s_alpha.png' % (tag, view))

    with Image.open(ref_path) as im:
        ref_size = im.size
    with Image.open(clay_path) as im:
        render_size = im.size
    ref = load_rgb(ref_path)
    render = load_rgb(clay_path, ref.size)                   # only resamples if res-scale != 1
    alpha = load_alpha(alpha_path, ref.size)
    if float(alpha.max()) == 0.0:
        print('WARN: alpha pass for %s is empty (no mesh pixels)' % view)
    elif float(alpha.min()) > 0.0:
        print('WARN: alpha pass for %s is fully opaque (transparent film not applied?)' % view)

    side_by_side = compose_side_by_side(view, ref, render, tag)
    overlay50 = compose_single(view, make_overlay50(ref, render), tag, '50% OVERLAY', accent=ACCENT,
                               footer='50% blend: original reference + calibrated clay render')
    silhouette = compose_single(
        view, make_silhouette_overlay(ref, alpha), tag, 'SILHOUETTE OVERLAY', accent=MAGENTA,
        footer='cyan = sculpt silhouette over original reference  |  magenta = silhouette contour')

    outputs = {}
    for name, img in (('side_by_side', side_by_side), ('overlay50', overlay50),
                      ('silhouette_overlay', silhouette)):
        path = stage_dir / ('%s_%s.png' % (view, name))
        img.save(path, optimize=True)
        outputs[name] = (path, img)

    metrics = mask_metrics(alpha, ref_size, render_size)
    return outputs, metrics


def main():
    ap = argparse.ArgumentParser(prog='make_compare.py', description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--stage', required=True, help='stage id, e.g. s0_base')
    ap.add_argument('--render-dir', required=True, help='directory with <tag>_<view>[_alpha].png')
    ap.add_argument('--tag', required=True, help='render tag used by render_v7.py')
    ap.add_argument('--out', default='', help='comparisons root (default: reconstruction/v7/jay/comparisons)')
    ap.add_argument('--views', default=','.join(VIEW_ORDER), help='comma separated views')
    ap.add_argument('--refs-dir', default='', help='reference crop directory (default: references/views/jay)')
    a = ap.parse_args()

    if not a.stage or any(ch in a.stage for ch in '/\\') or a.stage in ('.', '..'):
        ap.error('--stage must be a plain directory name')
    requested = [v.strip() for v in a.views.split(',') if v.strip()]
    if not requested:
        ap.error('no views given')
    views = [v for v in VIEW_ORDER if v in requested] + [v for v in requested if v not in VIEW_ORDER]

    render_dir = Path(a.render_dir).expanduser().resolve()
    refs_dir = Path(a.refs_dir).expanduser().resolve() if a.refs_dir else DEFAULT_REFS
    out_root = Path(a.out).expanduser().resolve() if a.out else DEFAULT_COMPARISONS
    stage_dir = out_root / a.stage
    stage_dir.mkdir(parents=True, exist_ok=True)

    built = {}
    metrics = {}
    for view in views:
        outputs, m = build_view(view, a.tag, refs_dir, render_dir, stage_dir)
        built[view] = outputs
        metrics[view] = m
        print('WROTE %s  mask_area=%d px  bbox=%s' % (stage_dir / (view + '_*.png'), m['mask_area_px'],
                                                       m['mask_bbox_px']), flush=True)

    # ---- 4-view comparison grid: rows = comparison type, columns = views ---
    row_keys = [('side_by_side', 'SIDE BY SIDE'), ('overlay50', '50% OVERLAY'),
                ('silhouette_overlay', 'SILHOUETTE OVERLAY')]
    cells = [[built[v][key][1] for v in views] for key, _ in row_keys]
    grid_path = stage_dir / ('%s_compare_4view.png' % a.stage)
    size = make_grid(grid_path, cells, [label for _, label in row_keys],
                     'STAGE %s  |  calibrated comparison' % a.stage,
                     'tag: %s  |  %d views' % (a.tag, len(views)))
    print('WROTE %s  %dx%d' % (grid_path, size[0], size[1]), flush=True)

    # ---- silhouette-only row ------------------------------------------------
    sil_cells = [[built[v]['silhouette_overlay'][1] for v in views]]
    sil_path = stage_dir / ('%s_silhouette_4view.png' % a.stage)
    size = make_grid(sil_path, sil_cells, [None],
                     'STAGE %s  |  silhouette overlay' % a.stage,
                     'tag: %s  |  cyan = sculpt silhouette over original reference' % a.tag,
                     accent=MAGENTA)
    print('WROTE %s  %dx%d' % (sil_path, size[0], size[1]), flush=True)

    # ---- metrics.json -------------------------------------------------------
    payload = {
        'stage': a.stage,
        'tag': a.tag,
        'views': views,
        'reference_dir': str(refs_dir),
        'render_dir': str(render_dir),
        'silhouette_definition': 'alpha >= 0.5 of <tag>_<view>_alpha.png (film-transparent Workbench pass)',
        'per_view': metrics,
        'notes': ('Mask area / bbox are in native reference-crop pixels of each view. '
                  'mask_bbox_px = [left, top, right, bottom] with right/bottom exclusive. '
                  'IoU is intentionally omitted: no reference silhouette mask exists.'),
    }
    metrics_path = stage_dir / 'metrics.json'
    metrics_path.write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')
    print('WROTE %s' % metrics_path, flush=True)
    print('DONE make_compare stage=%s tag=%s dir=%s' % (a.stage, a.tag, stage_dir), flush=True)


if __name__ == '__main__':
    main()
