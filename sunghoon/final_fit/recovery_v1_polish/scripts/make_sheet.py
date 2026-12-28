"""Compose QC views into a labelled contact sheet. Usage: python make_sheet.py <indir> <tag> <out.jpg> [names...]"""
import sys, os
from PIL import Image, ImageDraw
indir, tag, out = sys.argv[1], sys.argv[2], sys.argv[3]
names = sys.argv[4:] or ['front', 'left34', 'right34', 'leftprofile', 'rightprofile', 'rear34', 'rear']
cols = 4 if len(names) > 4 else len(names)
rows = (len(names) + cols - 1) // cols
im0 = Image.open(os.path.join(indir, f'{tag}_{names[0]}.jpg')); w, h = im0.size
sheet = Image.new('RGB', (cols * w, rows * h), (20, 20, 24)); d = ImageDraw.Draw(sheet)
for i, n in enumerate(names):
    p = os.path.join(indir, f'{tag}_{n}.jpg')
    if not os.path.exists(p): continue
    im = Image.open(p).convert('RGB'); x, y = (i % cols) * w, (i // cols) * h
    sheet.paste(im, (x, y)); d.rectangle([x + 4, y + 4, x + 8 + 8 * len(n), y + 20], fill=(0, 0, 0)); d.text((x + 8, y + 6), n, fill=(255, 255, 255))
sheet.save(out, quality=92); print('sheet', out, sheet.size)
