# corrected machine marks -> more training pictures. lab_fix.py <marks json> <fix file> <picture folder>
import json,sys,re,cv2,os
R='/home/user/sf/raw/'; C='wbdsatfgcm'; J=json.load(open(sys.argv[1])); src=sys.argv[3]; n=0
def iou(a,b):
    x=min(a[2],b[2])-max(a[0],b[0]); y=min(a[3],b[3])-max(a[1],b[1]); 
    return 0 if x<=0 or y<=0 else x*y/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-x*y)
for l in open(sys.argv[2]):
    if '|' not in l: continue
    k,ops,ad=[s.strip() for s in l.split('|')]; f=[x for x in J if x==k or x.startswith(k+'_')]
    if not f: print('?',k); continue
    f=f[0]; s=J[f]['s']; P=[[c,x0*s,y0*s,x1*s,y1*s] for c,x0,y0,x1,y1,q in J[f]['p']]; dead=set()
    for o in ops.split():
        if re.fullmatch(r'-\d+',o): dead.add(int(o[1:]))
        elif re.fullmatch(r'-[a-z]',o): dead|={i for i,p in enumerate(P) if p[0]==C.index(o[1])}
        elif '=' in o: a,b=o.split('='); P[int(a)][0]=C.index(b)
        elif o[0]=='x': a,b=o[1:].split('/'); x0,x1=map(float,a.split('-')); y0,y1=map(float,b.split('-')); h=[i for i,p in enumerate(P) if iou(p[1:],(x0,y0,x1,y1))>.55]; dead|=set(h); h or print('no hit',k,o)
        else: print('??',o)
    P=[p for i,p in enumerate(P) if i not in dead]
    for a in ad.split(';'):
        a=a.strip()
        if a: c,b=a.split(' '); xs,ys=b.split('/'); x0,x1=map(float,xs.split('-')); y0,y1=map(float,ys.split('-')); P.append([C.index(c),x0,y0,x1,y1])
    im=cv2.imread(f'{src}/{f}.jpg'); h,w=im.shape[:2]; o=[]
    for c,x0,y0,x1,y1 in P: x0,y0,x1,y1=max(0,x0/s),max(0,y0/s),min(w,x1/s),min(h,y1/s); o.append('%d %.5f %.5f %.5f %.5f'%(c,(x0+x1)/2/w,(y0+y1)/2/h,(x1-x0)/w,(y1-y0)/h))
    cv2.imwrite(R+f'ds/images/train/f{k}.jpg',im,[1,94]); open(R+f'ds/labels/train/f{k}.txt','w').write('\n'.join(o)); n+=1
print(n,'pictures added')
