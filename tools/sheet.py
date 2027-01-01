import sys,glob,os
from PIL import Image,ImageDraw
F=sorted(glob.glob(sys.argv[1])); a,b=int(sys.argv[2]),int(sys.argv[3]); F=F[a:b]; H=330; x=y=0; S=Image.new('RGB',(2000,H*4)); d=ImageDraw.Draw(S)
for f in F:
    try: i=Image.open(f).convert('RGB')
    except Exception: continue
    i=i.resize((int(i.width*(H-4)/i.height),H-4))
    if i.width>420: i=i.crop((i.width//2-210,0,i.width//2+210,H-4))
    if x+i.width>2000: x=0; y+=H
    S.paste(i,(x,y)); d.rectangle((x,y,x+170,y+12),fill=(0,0,0)); d.text((x+2,y),os.path.basename(f)[:-4],fill=(255,255,0)); x+=i.width+4
S.crop((0,0,2000,y+H)).save('/tmp/sheet.jpg',quality=88)
