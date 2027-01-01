# the sheets that are ready and not yet handed out -> a numbered part for the picture model: <out>/p<n>/f<front>.jpg + fronts.json
import json,os,sys,shutil
R='/home/user/sf/raw/'; C=R+'cards3/'; O=sys.argv[1]; N=int(sys.argv[2]) if len(sys.argv)>2 else 1600
G=json.load(open(R+'groups.json')); BL=json.load(open('/home/user/sf/site/data/buildings.json')); LG=C+'parts.json'; P=json.load(open(LG)) if os.path.exists(LG) else []
done={k for p in P for k in p}; J=[f[:-5] for f in os.listdir(C+'meta') if f[:-5] not in done and os.path.exists(C+'out/f'+f[:-5]+'.jpg')]; J.sort(key=int); J=J[:N]
if not J: sys.exit('nothing new')
d=f'{O}/p{len(P)+1}'; os.makedirs(d); m={}
for k in J:
    g=G[int(k)]; b=BL[g['b']] if g['b']<len(BL) and BL[g['b']][0]==g['b'] else next(b for b in BL if b[0]==g['b']); t=json.load(open(C+f'meta/{k}.json')); os.link(C+f'out/f{k}.jpg',f'{d}/f{k}.jpg'); m[k]=dict(width=round(g['l'],1),height=t['top'],built=b[4],use=b[5],photos=len(t['ph']))
json.dump(m,open(d+'/fronts.json','w'),indent=0); P.append(J); json.dump(P,open(LG,'w')); print(d,len(J))
