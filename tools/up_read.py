# the upper walls as read from the street photos (raw/up_out/*.tsv, see up_sheet.py) -> site/real-looks.js
import glob,json,re,collections
B=json.load(open('/home/user/sf/site/data/buildings.json')); O={}; bad=[]; H=re.compile('#[0-9a-fA-F]{6}$')
def ton(h):   # a wall's colour on a photo already holds the light; the sun and film curve here lift dark walls far more than pale ones
    v=[(int(h[i:i+2],16)/255)**2.2 for i in(1,3,5)]; y=.2126*v[0]+.7152*v[1]+.0722*v[2]; k=1-.48*max(0,1-y)**1.5; v=[(t+(y-t)*.38)*k for t in v]; return '#'+''.join('%02x'%round(255*min(1,max(0,t))**(1/2.2)) for t in v)
c=lambda v,a,b: max(a,min(b,float(v)))
for f in sorted(glob.glob('/home/user/sf/raw/up_out/*.tsv')):
    for l in open(f):
        q=[v.strip() for v in l.rstrip('\n').split('\t')]
        if len(q)<2 or not q[0].isdigit(): continue
        if q[1]=='-': O.setdefault(int(q[0]),None); continue
        try:
            i=int(q[0]); h=B[i][2]; assert len(q)>=17 and H.match(q[4]) and H.match(q[5]) and H.match(q[12])
            k=int(q[2]); m=int(q[3]); assert k in range(4) and m in range(5)
            O[i]=[k,m,ton(q[4]),ton(q[5]),round(c(q[6],.8,9),2),round(c(q[7],2.6,6),2),round(c(q[8],.2,.98),2),round(c(q[9],.3,.98),2),int(c(q[10],1,4)),round(c(q[11],3,min(16,h*.5)),1),q[12].lower(),round(c(q[13],.08,.44),2),int(q[14]),int(q[15]),int(q[16])]
        except Exception as e: bad.append((l[:60],repr(e)[:60]))
R={i:v for i,v in O.items() if v}
# tall buildings that no photo shows well: the stone of their own ground floor, and the window rows usual for their age
import gzip,base64
pk=[int(i) for i in json.load(open('/home/user/sf/raw/up_pick.json'))]; FT=json.load(open('/home/user/sf/raw/fronts_feet.json')); by=collections.defaultdict(list); est=0
for f in json.loads(gzip.decompress(base64.b64decode(json.load(open('/home/user/sf/site/data/fronts.json'))['z']))): f=FT.get(f['k'],f) if f.get('up') else f; by[f['b']].append(f)
for i in pk:
    if i in R or not by[i]: continue
    w=collections.Counter()
    for f in by[i]:
        m=f.get('gm') or f.get('m')
        if m and H.match(str(m[1])): w[m[1].lower()]+=((f['e'][0]-f['a'][0])**2+(f['e'][1]-f['a'][1])**2)**.5
    if not w: continue
    h=w.most_common(1)[0][0]; lo=max(int(h[a:a+2],16) for a in(1,3,5)); y=B[i][4] or 1925; old=y<1946
    if lo<96 and old: h='#b9ab97'   # a painted black shopfront says nothing about the wall above it
    t=ton(h); R[i]=([0,2 if B[i][2]>25 else 1,t,t,2.9,3.6,.5,.56,1,5.5,'#4a5054',.13,0,1] if old else [3,3,t,t,1.6,3.6,.93,.52,1,5.5,'#434c54',.2,0,0] if y<1975 else [0,3,t,t,2.2,3.5,.66,.58,1,5.5,'#4a5a64',.24,0,0])+[0]; est+=1
print(est,'by their ground floor')
open('/home/user/sf/site/real-looks.js','w').write('// How the upper walls of tall buildings look, read from street photos (Mapillary, CC BY-SA 4.0), by building row; about 160 that no photo shows well go by the stone of their own ground floor and their age:\n// kind, material, wall, trim, bay, floor, glass width, glass height, panes, ground floor, glass colour, mirror (as in real-facades.js), then arched top floor, old\nRS.READ = {\n'+',\n'.join(f'  {i}: {json.dumps(v[:14],separators=(", ",": "))}'.replace('"',"'") for i,v in sorted(R.items()))+'\n};\n')
print(len(O),'rows',len(R),'looks',len(bad),'bad',bad[:5]); print(collections.Counter((v[0],v[1]) for v in R.values()).most_common())
