"""NECK-view before/after sheet: left=before, right=after per view. python make_neck_compare.py <out.jpg> <before_dir> <after_dir> <tag>"""
import sys, os
from PIL import Image, ImageDraw
out, d1, d2, tag = sys.argv[1:5]
views = ['neck_front', 'neck_sideL', 'neck_under', 'neck_L34']
ims = [Image.open(os.path.join(d, f'{tag}_{v}.jpg')).convert('RGB') for v in views for d in (d1, d2)]
w, h = ims[0].size; sc = 0.6; tw, th = int(w * sc), int(h * sc)
top = 28
sheet = Image.new('RGB', (tw * 2, (th + top) * 2), (16, 16, 20)); dr = ImageDraw.Draw(sheet)
for i, v in enumerate(views):
    r, c = divmod(i, 2)
    for k, d in enumerate((d1, d2)):
        im = Image.open(os.path.join(d, f'{tag}_{v}.jpg')).convert('RGB').resize((tw // 2, th), Image.LANCZOS)
        sheet.paste(im, (c * tw + k * (tw // 2), r * (th + top) + top))
    dr.rectangle([c * tw, r * (th + top), c * tw + tw, r * (th + top) + top - 1], fill=(30, 30, 36))
    dr.text((c * tw + 6, r * (th + top) + 7), f'{v}   [left: Recovery V1 Polish | right: POLISH 02]', fill=(255, 235, 140))
sheet.save(out, quality=90); print('neck compare', out, sheet.size)
