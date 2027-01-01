import json,urllib.parse,subprocess,time,os,sys
from PIL import Image,ImageOps
D='/home/user/sf/raw/'; picks=json.load(open(D+'web/picks.json'))+[["omaha","One_Maritime_Plaza.jpg"]][:0]
meta={m[1].replace(' ','_'):m for m in json.load(open(D+'web/ph.json'))}
extra=[["oldstm","Chinatown,_San_Francisco_Old_Saint_Mary's_Cathedral_(2).jpg"]]
for m in meta:
    l=m.lower()
    for k,t in dict(sing='sing_chong',cbank='bank_of_canton',phone18='telephone',maritime='maritime',gamh='great_american',curran='curran',camhouse='donaldina_cameron_house',camkids='occidental_board').items():
        if t in l: extra.append([k,m])
seen=set(p[0] for p in picks)
for k,f in extra:
    while k in seen:k+='b'
    seen.add(k);picks.append([k,f])
json.dump(picks,open(D+'web/picks2.json','w'))
for k,f in picks:
    o=D+'ph/'+k+'.jpg'
    if os.path.exists(o): continue
    for w in (1280,960,800,640,500):
        r=subprocess.run(['curl','-sS','-A','photo-fetch/1.0','-o','/tmp/p.bin','-w','%{http_code}','https://commons.wikimedia.org/w/thumb.php?f='+urllib.parse.quote(f)+'&w=%d'%w],capture_output=True,text=True).stdout
        time.sleep(1.2)
        if r=='200':
            try: im=ImageOps.exif_transpose(Image.open('/tmp/p.bin')).convert('RGB')
            except Exception as e: r='bad'; continue
            im.thumbnail((1100,1100)); im.save(o,quality=80,optimize=True,progressive=True); break
        if r=='429': time.sleep(15)
    m=meta.get(f); print(k,r,w,(m or [0,0,'NOMETA',''])[2:4],flush=True)
