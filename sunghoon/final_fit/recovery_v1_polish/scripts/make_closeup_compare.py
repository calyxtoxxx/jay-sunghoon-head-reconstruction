"""Close-up before/after sheet. python make_closeup_compare.py <out.jpg> <v1dir> <poldir> <tag>"""
import sys, os
from PIL import Image, ImageDraw
out, d1, d2, tag = sys.argv[1:5]
views = ['temple_L', 'temple_R', 'ear_L_34', 'ear_L_side', 'ear_R_side', 'ear_L_back', 'jaw_L', 'neck']
ims = [Image.open(os.path.join(d, f'{tag}_{v}.jpg')).convert('RGB') for v in views for d in (d1, d2)]
w, h = ims[0].size; sc = 0.55; tw, th = int(w * sc), int(h * sc)
top = 28
rows = (len(views) + 3) // 4
sheet = Image.new('RGB', (tw * 4, (th + top) * rows), (16, 16, 20)); dr = ImageDraw.Draw(sheet)
for i, v in enumerate(views):
    r, c = divmod(i, 4)
    for k, (d, lab) in enumerate(((d1, 'V1'), (d2, 'POLISH'))):
        im = Image.open(os.path.join(d, f'{tag}_{v}.jpg')).convert('RGB').resize((tw // 2, th), Image.LANCZOS)
        x = c * tw + k * (tw // 2); y = r * (th + top) + top
        sheet.paste(im, (x, y))
    dr.rectangle([c * tw, r * (th + top), c * tw + tw, r * (th + top) + top - 1], fill=(30, 30, 36))
    dr.text((c * tw + 6, r * (th + top) + 7), f'{v}   [left: Recovery V1 | right: POLISH]', fill=(255, 235, 140))
sheet.save(out, quality=90); print('closeup compare', out, sheet.size)
