# Awnings that came from the business register sit at a fixed height; where that lands across the middle of a raised window they go to the window's head, one per window.
# Run after sg_fit.py and before fr_split.py/cityfile.py open.  python3 tools/fr_awn.py [write]
import json,gzip,base64,sys
p='site/data/fronts.json'; j=json.load(open(p)); F=json.loads(gzip.decompress(base64.b64decode(j['z'])))
L=F['fronts'] if isinstance(F,dict) and 'fronts' in F else F
L=L if isinstance(L,list) else list(L.values()); n=0
for f in L:
    out=[]
    for x in f.get('x') or []:
        if x[0]=='aw' and x[4]-x[3]<.47:
            u0,u1,z0,z1=x[1:5]; H=[]
            for w in f.get('W') or []:
                a,b,c,e=[q/100 for q in w[:4]]
                if min(b,u1)-max(a,u0)>.5*(b-a) and z0-1.2<c<z1 and z1<e-.5 and e<z1+4 and e-c>1: H.append((a,b,c,e))
            door=any(g[3]<1 and min(g[2],u1)-max(g[1],u0)>.3*(u1-u0) for g in f.get('g') or [])
            if H and not door:
                n+=1; e0=max(h[3] for h in H); H=sorted(h for h in H if abs(h[3]-e0)<.3); print(f['k'],f['b'],x[0],[round(q,2) for q in x[1:5]],str(x[7])[:40],'->',len(H),'windows, head',e0)
                if x[0]=='aw':
                    lit=max(range(len(H)),key=lambda i:H[i][1]-H[i][0])
                    for i,h in enumerate(H):
                        y=list(x); y[1:5]=[round(h[0]-.1,2),round(h[1]+.1,2),round(h[3]+.1-(z1-z0),2),round(h[3]+.1,2)]
                        out.append(y)
                    continue
                d=e0+.1-z1; x=list(x); x[3]=round(z0+d,3); x[4]=round(z1+d,3)
        out.append(x)
    if f.get('x'): f['x']=out
print(n,'awnings')
if len(sys.argv)>1 and n:
    j['z']=base64.b64encode(gzip.compress(json.dumps(F,separators=(',',':'),ensure_ascii=False).encode(),9,mtime=0)).decode(); json.dump(j,open(p,'w'),separators=(',',':'))
