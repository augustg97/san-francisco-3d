# contact sheets of the upper walls for a reader: 6 buildings a sheet, both photos side by side -> <out>/up_NN.jpg, list.tsv, credits.tsv
import json,sys,os; from PIL import Image,ImageDraw,ImageFont
R='/home/user/sf/raw/'; O=sys.argv[1]; os.makedirs(O,exist_ok=True); m=json.load(open(R+'up_meta.json')); B=json.load(open('/home/user/sf/site/data/buildings.json')); ids=sorted({int(k.split('_')[0]) for k in m}); f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15)
CW,CH=560,640; rows=[]; cr={}
for s in range(0,len(ids),6):
    o=Image.new('RGB',(CW*3,CH*2),(20,20,24)); d=ImageDraw.Draw(o)
    for n,b in enumerate(ids[s:s+6]):
        x,y=n%3*CW,n//3*CH; q=B[b]; d.rectangle((x,y,x+CW-3,y+CH-3),outline=(90,90,100)); d.text((x+8,y+5),f'{b}   {q[2]:.0f} m high, {q[8] or "?"} floors, built {q[4] or "?"}',(255,230,120),f); cx=x+8
        for k in(0,1):
            e=m.get(f'{b}_{k}')
            if not e: continue
            a=Image.open(R+f'up/{b}_{k}.jpg'); W,H=e[0],e[1]; sc=min((CH-52)/a.height,(CW/2-38)/a.width); a=a.resize((max(1,int(a.width*sc)),max(1,int(a.height*sc))),Image.LANCZOS); y0=y+42; o.paste(a,(cx+24,y0)); pm=a.height/H
            d.text((cx+24,y+24),'AB'[k]+f'  {W:.0f} m wide',(200,210,255),f); top=y0+3*pm; d.line((cx,top,cx+24,top),fill=(255,80,80),width=3); d.line((cx+24+a.width,top,cx+32+a.width,top),fill=(255,80,80),width=3); g=y0+a.height-pm
            for v in range(0,int(H-4)+1,10): d.line((cx+10,g-v*pm,cx+24,g-v*pm),fill=(255,255,255),width=2); 
            cr[e[2]]=e[3]; cx+=CW//2
        rows.append((b,round(q[2],1),q[8] or '',q[4] or '',s//6))
    o.save(f'{O}/up_{s//6:02d}.jpg',quality=86)
open(O+'/list.tsv','w').write('id\theight_m\tfloors\tyear\tsheet\n'+''.join('\t'.join(map(str,r))+'\n' for r in rows)); open(O+'/credits.tsv','w').write('Photos from Mapillary, CC BY-SA 4.0: https://www.mapillary.com/app/?pKey=<id>\n'+''.join(f'{i}\t{u}\n' for i,u in sorted(cr.items()))); print(len(rows),'buildings',s//6+1,'sheets')
