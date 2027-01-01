# the Chinese signs where the two readers differ, photo beside both readings -> /tmp/s/zh<n>.jpg
import json,re,cv2,numpy as np; from PIL import Image,ImageDraw,ImageFont
R='/home/user/sf/raw/ss/'; rd=lambda f:{a['id']:a for a in map(json.loads,open(R+f'ans/{f}.jsonl'))}; A,G=rd('astra'),rd('gemini'); Z=re.compile('[\u3400-\u9fff]'); F=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',19); zh=lambda a:[l[0] for l in a.get('L',[]) if Z.search(l[0])]; key=lambda L:''.join(sorted(re.sub('[^\u3400-\u9fff]','',''.join(L))))
D=[i for i in A if i in G and key(zh(A[i]))!=key(zh(G[i]))]; print(len(D),'differ')
json.dump(D,open(R+'ans/differ.json','w'))
W,H=490,190
for s in range(0,len(D),40):
    im=Image.new('RGB',(4*W,10*H),'white'); d=ImageDraw.Draw(im)
    for k,i in enumerate(D[s:s+40]):
        x,y=k%4*W,k//4*H; p=cv2.imread(R+f'c/{i}_p.png'); v=min((W-10)/p.shape[1],112/p.shape[0],4); p=cv2.resize(p,None,fx=v,fy=v,interpolation=cv2.INTER_CUBIC); im.paste(Image.fromarray(p[...,::-1]),(x+4,y+22)); d.text((x+4,y-3),f'{s+k} {i}',fill='red',font=F); d.text((x+4,y+134),'A '+' / '.join(zh(A[i]))[:46],fill='black',font=F); d.text((x+4,y+158),'G '+' / '.join(zh(G[i]))[:46],fill='blue',font=F)
    im.save(f'/tmp/s/zh{s//40}.jpg',quality=85)
