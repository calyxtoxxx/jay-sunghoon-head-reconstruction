"""Build before/after comparison sheets from QC view dirs with identical rigs. Usage:
python make_compare.py <out.jpg> label1=dir1/tag1 label2=dir2/tag2 ...
Each dir contains <tag>_<view>.jpg for views front,left34,right34,leftprofile,rightprofile,rear34,rear
"""
import sys, os
from PIL import Image, ImageDraw
out = sys.argv[1]; specs = []
for s in sys.argv[2:]:
    label, rest = s.rsplit('=', 1); d, tag = rest.rsplit('/', 1); specs.append((label, d, tag))
views = ['front', 'left34', 'right34', 'leftprofile', 'rightprofile']
rows = []
for label, d, tag in specs:
    ims = []
    for v in views:
        p = os.path.join(d, f'{tag}_{v}.jpg')
        ims.append(Image.open(p).convert('RGB') if os.path.exists(p) else Image.new('RGB', (560, 720), (20, 20, 24)))
    rows.append((label, ims))
w, h = rows[0][1][0].size
top = 30
sheet = Image.new('RGB', (w * len(views), (h + top) * len(rows)), (16, 16, 20))
dr = ImageDraw.Draw(sheet)
for r, (label, ims) in enumerate(rows):
    y0 = r * (h + top)
    dr.rectangle([0, y0, w * len(views), y0 + top - 1], fill=(30, 30, 36))
    dr.text((8, y0 + 8), label, fill=(255, 235, 140))
    for c, (v, im) in enumerate(zip(views, ims)):
        sheet.paste(im, (c * w, y0 + top))
        if r == 0:
            dr.rectangle([c * w + 4, y0 + 4, c * w + 100, y0 + 22], fill=(0, 0, 0)); dr.text((c * w + 8, y0 + 6), v, fill=(255, 255, 255))
sheet.save(out, quality=90); print('compare', out, sheet.size)
