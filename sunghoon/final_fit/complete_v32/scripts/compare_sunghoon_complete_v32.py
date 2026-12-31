from PIL import Image
from pathlib import Path
R=Path(r'F:\jhcse\flow-character-rebuild')
out=R/'renders/snaphead/Sunghoon_Complete_V32'
def fit(im,h): return im.resize((int(im.width*h/im.height),h))
sheet=Image.new('RGB',(3*560,2*900),(30,30,32))
for i,(refn,renn) in enumerate([('front.jpg','front.png'),('side.jpg','side.png'),('back.jpg','back.png')]):
    ref=fit(Image.open(R/'references/sunghoon'/refn).convert('RGB'),900)
    ren=fit(Image.open(out/renn).convert('RGB'),900)
    sheet.paste(ref,(i*560+(560-ref.width)//2,0)); sheet.paste(ren,(i*560+(560-ren.width)//2,900))
sheet.save(out/'reference_vs_final_fullbody.jpg',quality=92)
port=fit(Image.open(R/'references/sunghoon_identity/sunghoon_base.jpeg').convert('RGB'),900)
ff=fit(Image.open(out/'face_front.png').convert('RGB'),900)
fq=fit(Image.open(out/'face_threequarter.png').convert('RGB'),900)
fs=Image.new('RGB',(port.width+1800,900),(30,30,32)); fs.paste(port,(0,0)); fs.paste(ff,(port.width,0)); fs.paste(fq,(port.width+900,0))
fs.save(out/'reference_vs_final_face.jpg',quality=92)
print('sheets ok')
