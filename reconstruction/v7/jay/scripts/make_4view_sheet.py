"""make_4view_sheet.py - compose the labelled 4-view clay sheet <tag>_4view.png.

Runs under any Python with PIL + numpy (not Blender's bundled Python):

    python make_4view_sheet.py --render-dir DIR --tag TAG
        [--views front,threequarter,side,back] [--out PATH]

Reads <render-dir>/<tag>_<view>.png (the opaque clay pass written by render_v7.py)
and writes <render-dir>/<tag>_4view.png: a full-width dark header strip carrying the
tag, followed by one captioned column per view. Columns share the widest image
width; every image keeps its native pixel size (no scaling, aspect preserved) and
is centred in its column.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

VIEW_ORDER = ['front', 'threequarter', 'side', 'back']

BG = (10, 11, 13)
BAR = (18, 20, 24)
LINE = (46, 50, 58)
TXT = (236, 238, 242)
DIM = (152, 158, 168)
ACCENT = (0, 229, 255)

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
        except TypeError:                                        # Pillow < 10.1 has a fixed-size bitmap font
            font = ImageFont.load_default()
    _FONT_CACHE[key] = font
    return font


def make_sheet(render_dir, tag, views, out_path):
    items = []
    for view in views:
        path = render_dir / ('%s_%s.png' % (tag, view))
        if not path.is_file():
            raise FileNotFoundError('clay render missing: %s' % path)
        with Image.open(path) as im:
            items.append((view, im.convert('RGB').copy()))

    hdr_h, pad, gap, cap_h = 78, 18, 12, 40
    col_w = max(im.width for _, im in items)
    img_h = max(im.height for _, im in items)
    n = len(items)
    W = 2 * pad + n * col_w + (n - 1) * gap
    H = hdr_h + pad + img_h + cap_h + pad
    sheet = Image.new('RGB', (W, H), BG)
    draw = ImageDraw.Draw(sheet)

    # ---- dark header strip with tag + view list ---------------------------
    draw.rectangle([0, 0, W - 1, hdr_h - 1], fill=BAR)
    draw.rectangle([0, hdr_h - 1, W - 1, hdr_h - 1], fill=LINE)
    draw.rectangle([0, 0, 5, hdr_h - 2], fill=ACCENT)
    draw.text((pad + 6, (hdr_h - 1) // 2), tag, font=load_font(30, True), fill=TXT, anchor='lm')
    subtitle = 'calibrated ortho clay  |  ' + '  /  '.join(views)
    draw.text((W - pad, (hdr_h - 1) // 2), subtitle, font=load_font(18), fill=DIM, anchor='rm')

    # ---- one column per view ---------------------------------------------
    top = hdr_h + pad
    cap_y = top + img_h
    for i, (view, im) in enumerate(items):
        x0 = pad + i * (col_w + gap)
        sheet.paste(im, (x0 + (col_w - im.width) // 2, top))
        draw.rectangle([x0, cap_y, x0 + col_w - 1, cap_y + cap_h - 1], fill=BAR)
        draw.rectangle([x0, cap_y, x0 + col_w - 1, cap_y], fill=LINE)
        draw.rectangle([x0, cap_y, x0 + 3, cap_y + cap_h - 1], fill=ACCENT)
        draw.text((x0 + 16, cap_y + cap_h // 2), view.upper(), font=load_font(20, True), fill=TXT, anchor='lm')
        draw.text((x0 + col_w - 14, cap_y + cap_h // 2), '%d x %d px' % (im.width, im.height),
                  font=load_font(16), fill=DIM, anchor='rm')

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, optimize=True)
    return out_path, sheet.size


def main():
    ap = argparse.ArgumentParser(prog='make_4view_sheet.py', description=__doc__)
    ap.add_argument('--render-dir', required=True)
    ap.add_argument('--tag', required=True)
    ap.add_argument('--views', default=','.join(VIEW_ORDER))
    ap.add_argument('--out', default='', help='default: <render-dir>/<tag>_4view.png')
    a = ap.parse_args()
    render_dir = Path(a.render_dir).expanduser().resolve()
    requested = [v.strip() for v in a.views.split(',') if v.strip()]
    views = [v for v in VIEW_ORDER if v in requested] + [v for v in requested if v not in VIEW_ORDER]
    out_path = Path(a.out).expanduser().resolve() if a.out else render_dir / ('%s_4view.png' % a.tag)
    path, size = make_sheet(render_dir, a.tag, views, out_path)
    print('WROTE_SHEET %s %dx%d views=%s' % (path, size[0], size[1], ','.join(views)))


if __name__ == '__main__':
    main()
